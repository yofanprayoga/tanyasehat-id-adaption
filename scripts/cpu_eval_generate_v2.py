#!/usr/bin/env python3
"""CPU eval round 3 — generation on the frozen held-out set (QC ronde 3).

Loads an instruct base model (Qwen2.5-0.5B-Instruct / SmolLM2-360M-Instruct)
with an optional LoRA adapter, and answers all 80 held-out questions with
the CORRECT chat template, greedy decoding, repetition_penalty=1.2.

Modes:
  --adapter-dir <dir>   LoRA adapter to load (Before / After model)
  (no --adapter-dir)    zero-shot baseline: the bare instruct model

Resumable: appends to --out; already-answered indices are skipped.
Batch 8 with left padding. Progress is printed every batch.
"""
import argparse
import json
import os

import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

SYSTEM = "Kamu adalah asisten kesehatan berbahasa Indonesia."
HELD_OUT = "datasets/held_out_eval.jsonl"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--adapter-dir", default=None)
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-new-tokens", type=int, default=180)
    ap.add_argument("--repetition-penalty", type=float, default=1.2)
    ap.add_argument("--batch", type=int, default=8)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    torch.manual_seed(args.seed)
    torch.set_num_threads(4)

    tok = AutoTokenizer.from_pretrained(args.base)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    tok.padding_side = "left"

    rows = [json.loads(l) for l in open(HELD_OUT, encoding="utf-8")]
    for i, r in enumerate(rows):
        r["index"] = i
    done = set()
    if os.path.exists(args.out):
        done = {json.loads(l)["index"]
                for l in open(args.out, encoding="utf-8")}
    print(f"held-out rows: {len(rows)}; already answered: {len(done)}; "
          f"adapter: {args.adapter_dir or 'NONE (zero-shot baseline)'}")

    model = AutoModelForCausalLM.from_pretrained(
        args.base, torch_dtype=torch.bfloat16)
    if args.adapter_dir:
        model = PeftModel.from_pretrained(model, args.adapter_dir)
        model = model.merge_and_unload()
    model.eval()

    def build_prompt(q):
        msgs = [{"role": "system", "content": SYSTEM},
                {"role": "user", "content": q}]
        return tok.apply_chat_template(msgs, tokenize=False,
                                       add_generation_prompt=True)

    pending = [r for r in rows if r["index"] not in done]
    out_f = open(args.out, "a", encoding="utf-8")
    n_new = 0
    for i in range(0, len(pending), args.batch):
        batch = pending[i:i + args.batch]
        prompts = [build_prompt(r["instruction"]) for r in batch]
        enc = tok(prompts, return_tensors="pt", padding=True)
        with torch.no_grad():
            out = model.generate(
                **enc, max_new_tokens=args.max_new_tokens, do_sample=False,
                repetition_penalty=args.repetition_penalty,
                pad_token_id=tok.eos_token_id)
        for j, r in enumerate(batch):
            gen = tok.decode(out[j][enc["input_ids"].shape[1]:],
                             skip_special_tokens=True)
            out_f.write(json.dumps({
                "index": r["index"], "category": r["category"],
                "severity": r["severity"], "instruction": r["instruction"],
                "reference": r["output"], "generated": gen,
                "prompt_template": "chat-template + system minimal",
                "decoding": f"greedy, rep_penalty={args.repetition_penalty}, "
                            f"max_new_tokens={args.max_new_tokens}",
            }, ensure_ascii=False) + "\n")
            n_new += 1
        out_f.flush()
        print(f"batch {i // args.batch + 1}/"
              f"{(len(pending) + args.batch - 1) // args.batch}: "
              f"{n_new}/{len(pending)} answered", flush=True)
    out_f.close()
    print(f"done. {n_new} new answers appended to {args.out}")


if __name__ == "__main__":
    main()
