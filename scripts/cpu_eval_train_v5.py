#!/usr/bin/env python3
"""CPU eval round 5 re-run — LoRA fine-tune with MAX_LEN=1024.

Identical to scripts/cpu_eval_train_v2.py EXCEPT:
  - MAX_LEN is a --max-len flag (default 1024, pre-flight verified 0/147
    truncated on the v5 sample; the 512 run truncated 104/147 answers
    mid-way, which is the root cause of the v5-512 negative finding).
  - Completed-dir guard: if the out-dir already holds a finished adapter +
    train_log.json, exit 0 instead of re-training (re-running train on a
    finished out-dir overwrote train_log.json with final_loss 0.0 — legacy
    bug, see EVAL.md §12).
  - --gradient-checkpointing: OOM mitigation ladder for MAX_LEN=1024
    (seed 42 was SIGKILLed, exit 137, at step 82/222 on 2026-12-04 ~14:08
    UTC). Trades ~30% slower steps for much lower activation memory; batch
    size and step count are unchanged, so the protocol stays comparable.
  - 2026-12-04 14:20 UTC (owner order): gradient checkpointing ALWAYS ON,
    per_device_train_batch_size=1 + gradient_accumulation_steps=2, so the
    EFFECTIVE batch stays 2 (identical to the 512 run) and the optimizer
    step count stays 222 — resume from checkpoint-80 stays compatible
    (same examples-per-optimizer-step mapping). Dynamic padding was
    ALREADY in the collator (pads to the longest sequence IN THE BATCH,
    never to MAX_LEN), so MAX_LEN stays 1024 (pre-flight 0/147 truncated).

Trains Qwen2.5-0.5B-Instruct with LoRA on CPU:
  After v5: datasets/cpu_eval_train_after_v5_sample147.jsonl (147 rows)
Everything else (chat template, prompt masking, LoRA r=16, 3 epochs,
lr 2e-4, checkpoints every 10 steps + auto-resume) is byte-identical logic
to train_v2.py.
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
MAX_LEN = 1024  # default; overridden by --max-len (pre-flight: 0/147 truncated)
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
    ap.add_argument("--batch", type=int, default=1,
                    help="micro-batch size (owner order 2026-12-04: 1, "
                         "with --grad-accum 2 -> effective batch 2, same "
                         "as the 512 run)")
    ap.add_argument("--grad-accum", type=int, default=2,
                    help="gradient accumulation steps (effective batch = "
                         "batch x grad-accum)")
    ap.add_argument("--lora-r", type=int, default=16)
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--max-len", type=int, default=1024,
                    help="truncate each example to this many tokens "
                         "(pre-flight: 1024 -> 0/147 truncated on v5)")
    ap.add_argument("--max-steps", type=int, default=-1,
                    help="smoke-test only: cap training steps")
    ap.add_argument("--limit-rows", type=int, default=0,
                    help="smoke-test only: use only the first N rows")
    args = ap.parse_args()

    global MAX_LEN
    MAX_LEN = args.max_len

    # Completed-dir guard (legacy-bug fix): a finished out-dir already holds
    # adapter + train_log.json with the real final_loss. Re-running train
    # here would resume from the final checkpoint, do 0 steps, and overwrite
    # train_log.json with final_loss 0.0. Skip instead.
    done_log = os.path.join(args.out_dir, "train_log.json")
    done_adapter = os.path.join(args.out_dir, "adapter_model.safetensors")
    if os.path.isfile(done_log) and os.path.isfile(done_adapter):
        print(f"already completed, skipping: {args.out_dir}")
        return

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
    # Gradient checkpointing ALWAYS ON (owner order 2026-12-04, anti-OOM):
    # recompute activations in backward. PEFT needs input grads enabled,
    # else backward fails (no grad flows to the embeddings).
    model.gradient_checkpointing_enable(
        gradient_checkpointing_kwargs={"use_reentrant": False})
    model.enable_input_require_grads()
    print("gradient checkpointing ENABLED (always-on, owner order)")

    targs = TrainingArguments(
        output_dir=args.out_dir,
        per_device_train_batch_size=args.batch,
        gradient_accumulation_steps=args.grad_accum,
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
        gradient_checkpointing=True,
        gradient_checkpointing_kwargs={"use_reentrant": False},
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
           "max_len": MAX_LEN,
           "gradient_checkpointing": True,
           "grad_accum": args.grad_accum,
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
