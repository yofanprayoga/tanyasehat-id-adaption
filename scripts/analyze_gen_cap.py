#!/usr/bin/env python3
"""Measure how many generated answers hit the max_new_tokens cap exactly.

Tokenizes each `generated` answer with the base tokenizer (no special
tokens) and counts len == max_new_tokens. Used to test the "180-token cap"
diagnostic (EVAL.md §12.4: 73-78/80 v5-1024 answers hit the 180 cap) and
its 320-token ablation counterpart.

Usage:
    .venv-cpu/bin/python scripts/analyze_gen_cap.py \
        --gen-dir evaluation/cpu_eval_v5_1024_320tok --max-new-tokens 320
"""
import argparse
import json
import os

from transformers import AutoTokenizer


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gen-dir", required=True)
    ap.add_argument("--max-new-tokens", type=int, required=True)
    ap.add_argument("--base", default="models/Qwen2.5-0.5B-Instruct")
    args = ap.parse_args()

    tok = AutoTokenizer.from_pretrained(args.base)
    out = {}
    for name in ["zeroshot", "before", "after_seed42", "after_seed43",
                 "after_seed44"]:
        path = os.path.join(args.gen_dir, f"gen_{name}.jsonl")
        rows = [json.loads(l) for l in open(path, encoding="utf-8")]
        lens = [len(tok(r["generated"], add_special_tokens=False)
                    ["input_ids"]) for r in rows]
        hits = sum(1 for n in lens if n >= args.max_new_tokens)
        out[name] = {
            "n": len(rows),
            "cap": args.max_new_tokens,
            "hit_cap": hits,
            "mean_gen_tokens": round(sum(lens) / len(lens), 1),
            "max_gen_tokens": max(lens),
            "min_gen_tokens": min(lens),
        }
        print(f"{name}: {hits}/{len(rows)} hit cap {args.max_new_tokens}, "
              f"mean {out[name]['mean_gen_tokens']} tok, "
              f"range {min(lens)}-{max(lens)}")
    with open(os.path.join(args.gen_dir, "gen_cap_analysis.json"),
              "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    print(f"wrote {args.gen_dir}/gen_cap_analysis.json")


if __name__ == "__main__":
    main()
