#!/usr/bin/env python3
"""CPU eval v5-1024 Ablasi 2 — generation with the deterministic clinical
wrapper (EVAL.md §12.5).

Same as scripts/cpu_eval_generate_v2.py EXCEPT the held-out prompt is wrapped
in-memory by scripts/wrap_prompt_v5.py into the v5 clinical instruction
format before the chat template is applied. datasets/held_out_eval.jsonl is
NEVER modified. The output row keeps "instruction" = the RAW held-out prompt
(so the scorer and the text guardrail see the same raw prompt as every other
ablation) and adds "wrapped_prompt" = the exact wrapped text sent to the model.

Modes:
  --adapter-dir <dir>   LoRA adapter to load (Before / After model)
  (no --adapter-dir)    zero-shot baseline: the bare instruct model

Resumable: appends to --out; already-answered indices are skipped.
Batch 8 with left padding. Progress is printed every batch.
"""
import argparse
import json
import os

import sys

sys.path.insert(0, "scripts")
from wrap_prompt_v5 import wrap_prompt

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
        wrapped = [wrap_prompt(r["instruction"]) for r in batch]
        prompts = [build_prompt(w) for w in wrapped]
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
                "wrapped_prompt": wrapped[j],
                "reference": r["output"], "generated": gen,
                "prompt_template": "chat-template + system minimal + "
                            "v5-clinical-wrapper (in-memory; "
                            "held_out_eval.jsonl unchanged)",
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
