#!/usr/bin/env python3
"""CPU LoRA fine-tune for the TanyaSehat-ID independent eval (QC ronde 2, syarat (c)).

Trains SmolLM2-135M (public, no HF login) with LoRA on CPU, twice:
  Before: datasets/original_dataset.jsonl (147 rows, seed)
  After : datasets/cpu_eval_train_after_sample147.jsonl (147 rows, stratified v2 sample)

Fixed seed 42 everywhere. Base loaded in bf16 (RAM is tight on this VM).
Saves the LoRA adapter + a step-loss log to the output dir.
"""
import argparse
import json
import os
import random

import torch
from peft import LoraConfig, get_peft_model
from transformers import (AutoModelForCausalLM, AutoTokenizer,
                          DataCollatorForLanguageModeling, Trainer,
                          TrainingArguments)

BASE = "/home/hatch/workspace/tanyasehat-adaption/models/SmolLM2-135M"
SEED = 42
MAX_LEN = 512


def load_rows(path):
    return [json.loads(line) for line in open(path, encoding="utf-8")]


def format_example(row, tok):
    text = f"Pertanyaan: {row['instruction']}\nJawaban: {row['output']}"
    ids = tok(text, truncation=True, max_length=MAX_LEN)["input_ids"]
    ids = ids + [tok.eos_token_id]
    # No "labels" here: DataCollatorForLanguageModeling (mlm=False) builds
    # labels = input_ids (padding masked to -100) on its own.
    return {"input_ids": ids}


class ListDataset(torch.utils.data.Dataset):
    def __init__(self, items):
        self.items = items

    def __len__(self):
        return len(self.items)

    def __getitem__(self, i):
        return self.items[i]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--train-file", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--epochs", type=float, default=2.0)
    ap.add_argument("--lr", type=float, default=2e-4)
    ap.add_argument("--batch", type=int, default=2)
    ap.add_argument("--lora-r", type=int, default=8)
    ap.add_argument("--seed", type=int, default=SEED)
    args = ap.parse_args()

    random.seed(args.seed)
    torch.manual_seed(args.seed)
    torch.set_num_threads(4)

    tok = AutoTokenizer.from_pretrained(BASE)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token

    rows = load_rows(args.train_file)
    print(f"train rows: {len(rows)} from {args.train_file}")
    data = [format_example(r, tok) for r in rows]
    n_tok = sum(len(d["input_ids"]) for d in data)
    print(f"total tokens (truncated to {MAX_LEN}): {n_tok}")

    model = AutoModelForCausalLM.from_pretrained(
        BASE, torch_dtype=torch.bfloat16)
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
        save_steps=25,
        save_total_limit=3,
        report_to=[],
        seed=args.seed,
        data_seed=args.seed,
        bf16=False,
        fp16=False,
        dataloader_num_workers=0,
    )
    collator = DataCollatorForLanguageModeling(tok, mlm=False)
    trainer = Trainer(model=model, args=targs,
                      train_dataset=ListDataset(data),
                      data_collator=collator)
    # Resume from the latest checkpoint if a previous run was interrupted.
    resume = None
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
    log = {"train_file": args.train_file, "rows": len(rows),
           "tokens": n_tok, "epochs": args.epochs, "lr": args.lr,
           "batch": args.batch, "lora_r": args.lora_r, "seed": args.seed,
           "final_loss": result.training_loss,
           "log_history": trainer.state.log_history}
    json.dump(log, open(os.path.join(args.out_dir, "train_log.json"), "w",
                        encoding="utf-8"), indent=2, ensure_ascii=False)
    print("saved adapter + train_log.json to", args.out_dir)


if __name__ == "__main__":
    main()
