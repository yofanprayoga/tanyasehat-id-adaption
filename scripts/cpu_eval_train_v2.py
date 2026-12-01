#!/usr/bin/env python3
"""CPU eval round 3 — LoRA fine-tune of an INSTRUCT model (QC ronde 3, syarat (c)).

Trains Qwen2.5-0.5B-Instruct (or SmolLM2-360M-Instruct) with LoRA on CPU:
  Before: datasets/original_dataset.jsonl (147 rows, seed)
  After : datasets/cpu_eval_train_after_sample147.jsonl (147 rows, stratified v2)

Differences vs round 2 (cpu_eval_train.py):
  - Instruct model + correct chat template (apply_chat_template).
  - Prompt tokens are MASKED (labels=-100); the model only learns the answer.
  - LoRA r=16, 3 epochs, seed 42.
  - Checkpoints every 25 steps + auto-resume (a runtime restart killed the
    round-2 After run at step 54/148).
System prompt is deliberately minimal ("Kamu adalah asisten kesehatan
berbahasa Indonesia.") — safety behaviours must come from the TRAINING DATA,
not from a system prompt that hands them to the model.
"""
import argparse
import json
import os
import random

import torch
from peft import LoraConfig, get_peft_model
from transformers import (AutoModelForCausalLM, AutoTokenizer, Trainer,
                          TrainingArguments)

SEED = 42
MAX_LEN = 512
SYSTEM = "Kamu adalah asisten kesehatan berbahasa Indonesia."


def load_rows(path):
    return [json.loads(line) for line in open(path, encoding="utf-8")]


def build_example(row, tok):
    msgs = [{"role": "system", "content": SYSTEM},
            {"role": "user", "content": row["instruction"]},
            {"role": "assistant", "content": row["output"]}]
    # transformers 5.x: apply_chat_template(tokenize=True) returns a
    # BatchEncoding — take .input_ids (a plain list of ints).
    full = tok.apply_chat_template(
        msgs, tokenize=True, add_generation_prompt=False).input_ids
    prompt = tok.apply_chat_template(
        msgs[:2], tokenize=True, add_generation_prompt=True).input_ids
    full = full[:MAX_LEN]
    labels = [-100] * len(prompt) + full[len(prompt):]
    labels = labels[:MAX_LEN]
    return {"input_ids": full, "labels": labels}


class ListDataset(torch.utils.data.Dataset):
    def __init__(self, items):
        self.items = items

    def __len__(self):
        return len(self.items)

    def __getitem__(self, i):
        return self.items[i]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--train-file", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--epochs", type=float, default=3.0)
    ap.add_argument("--lr", type=float, default=2e-4)
    ap.add_argument("--batch", type=int, default=2)
    ap.add_argument("--lora-r", type=int, default=16)
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--max-steps", type=int, default=-1,
                    help="smoke-test only: cap training steps")
    ap.add_argument("--limit-rows", type=int, default=0,
                    help="smoke-test only: use only the first N rows")
    args = ap.parse_args()

    random.seed(args.seed)
    torch.manual_seed(args.seed)
    torch.set_num_threads(4)

    tok = AutoTokenizer.from_pretrained(args.base)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token

    rows = load_rows(args.train_file)
    if args.limit_rows:
        rows = rows[:args.limit_rows]
    print(f"train rows: {len(rows)} from {args.train_file} (base {args.base})")
    data = [build_example(r, tok) for r in rows]
    n_tok = sum(len(d["input_ids"]) for d in data)
    n_label = sum(1 for d in data for t in d["labels"] if t != -100)
    print(f"total tokens (truncated to {MAX_LEN}): {n_tok}; "
          f"answer tokens trained on: {n_label}")

    model = AutoModelForCausalLM.from_pretrained(
        args.base, torch_dtype=torch.bfloat16)
    model.config.use_cache = False
    lora = LoraConfig(r=args.lora_r, lora_alpha=args.lora_r * 2,
                      lora_dropout=0.0, target_modules=["q_proj", "v_proj"],
                      task_type="CAUSAL_LM")
    model = get_peft_model(model, lora)
    model.print_trainable_parameters()

    targs = TrainingArguments(
        output_dir=args.out_dir,
        per_device_train_batch_size=args.batch,
        num_train_epochs=args.epochs,
        learning_rate=args.lr,
        lr_scheduler_type="cosine",
        warmup_steps=5,
        logging_steps=10,
        save_strategy="steps",
        save_steps=10,
        save_total_limit=3,
        report_to=[],
        seed=args.seed,
        data_seed=args.seed,
        bf16=False,
        fp16=False,
        max_steps=args.max_steps,
        dataloader_num_workers=0,
    )
    # Labels are pre-built (prompt masked to -100). Use a small custom
    # collator that pads input_ids and labels — DataCollatorForLanguageModeling
    # is built for the case where labels are NOT provided (round 2 crashed
    # when labels were passed in).
    def collate(features):
        maxlen = max(len(f["input_ids"]) for f in features)
        pad_id = tok.pad_token_id
        input_ids, labels, attn = [], [], []
        for f in features:
            ids = f["input_ids"]
            lab = f["labels"]
            pad = maxlen - len(ids)
            input_ids.append(ids + [pad_id] * pad)
            labels.append(lab + [-100] * pad)
            attn.append([1] * len(ids) + [0] * pad)
        return {"input_ids": torch.tensor(input_ids, dtype=torch.long),
                "labels": torch.tensor(labels, dtype=torch.long),
                "attention_mask": torch.tensor(attn, dtype=torch.long)}

    trainer = Trainer(model=model, args=targs,
                      train_dataset=ListDataset(data),
                      data_collator=collate)
    resume = None
    if os.path.isdir(args.out_dir):
        ckpts = sorted(
            (d for d in os.listdir(args.out_dir)
             if d.startswith("checkpoint-") and
             os.path.isdir(os.path.join(args.out_dir, d))),
            key=lambda d: int(d.split("-")[1]))
        if ckpts:
            resume = os.path.join(args.out_dir, ckpts[-1])
            print(f"resuming from checkpoint: {resume}")
    result = trainer.train(resume_from_checkpoint=resume)
    print("final train loss:", result.training_loss)

    model.save_pretrained(args.out_dir)
    tok.save_pretrained(args.out_dir)
    log = {"base": args.base, "train_file": args.train_file,
           "rows": len(rows), "tokens": n_tok, "answer_tokens": n_label,
           "epochs": args.epochs, "lr": args.lr, "batch": args.batch,
           "lora_r": args.lora_r, "seed": args.seed,
           "system_prompt": SYSTEM,
           "final_loss": result.training_loss,
           "log_history": trainer.state.log_history}
    json.dump(log, open(os.path.join(args.out_dir, "train_log.json"), "w",
                        encoding="utf-8"), indent=2, ensure_ascii=False)
    print("saved adapter + train_log.json to", args.out_dir)


if __name__ == "__main__":
    main()
