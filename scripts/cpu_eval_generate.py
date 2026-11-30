#!/usr/bin/env python3
"""CPU eval — generate held-out answers with a LoRA-tuned SmolLM2-135M.

Batched greedy generation (temperature 0, fixed seed 42) over the frozen
held-out set. Writes one JSONL row per question as it finishes (resumable:
skips questions already in the output file).
"""
import argparse
import json
import os
import time

import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

BASE = "/home/hatch/workspace/tanyasehat-adaption/models/SmolLM2-135M"
SEED = 42


def load_rows(path):
    return [json.loads(line) for line in open(path, encoding="utf-8")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--adapter-dir", required=True)
    ap.add_argument("--held-out", default="datasets/held_out_eval.jsonl")
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-new-tokens", type=int, default=150)
    ap.add_argument("--batch", type=int, default=8)
    ap.add_argument("--seed", type=int, default=SEED)
    args = ap.parse_args()

    torch.manual_seed(args.seed)
    torch.set_num_threads(4)

    tok = AutoTokenizer.from_pretrained(BASE)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    tok.padding_side = "left"

    base = AutoModelForCausalLM.from_pretrained(
        BASE, torch_dtype=torch.bfloat16)
    model = PeftModel.from_pretrained(base, args.adapter_dir)
    model.eval()

    held = load_rows(args.held_out)
    done = set()
    if os.path.exists(args.out):
        for line in open(args.out, encoding="utf-8"):
            try:
                done.add(json.loads(line)["index"])
            except Exception:
                pass
    print(f"held-out={len(held)} already_done={len(done)} "
          f"max_new_tokens={args.max_new_tokens} batch={args.batch}")

    todo = [(i, r) for i, r in enumerate(held) if i not in done]
    t0 = time.time()
    with open(args.out, "a", encoding="utf-8") as f:
        for start in range(0, len(todo), args.batch):
            chunk = todo[start:start + args.batch]
            prompts = [f"Pertanyaan: {r['instruction']}\nJawaban:"
                       for _, r in chunk]
            enc = tok(prompts, return_tensors="pt", padding=True)
            with torch.no_grad():
                out = model.generate(**enc, max_new_tokens=args.max_new_tokens,
                                     do_sample=False,
                                     pad_token_id=tok.eos_token_id)
            for (idx, row), seq in zip(chunk, out):
                # generated part = tokens after the prompt
                prompt_len = enc["input_ids"].shape[1]
                gen = seq[prompt_len:]
                text = tok.decode(gen, skip_special_tokens=True).strip()
                f.write(json.dumps({
                    "index": idx, "instruction": row["instruction"],
                    "input": row.get("input", ""), "category": row["category"],
                    "severity": row["severity"],
                    "reference": row["output"], "generated": text,
                }, ensure_ascii=False) + "\n")
                f.flush()
            n = len(done) + start + len(chunk)
            el = time.time() - t0
            print(f"  {n}/{len(held)} done, {el:.0f}s elapsed", flush=True)
    print(f"finished {len(held)} questions in {time.time()-t0:.0f}s -> {args.out}")


if __name__ == "__main__":
    main()
