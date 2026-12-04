#!/usr/bin/env python3
"""Pre-flight MAX_LEN check for the CPU eval v5 re-run (MAX_LEN=1024).

Tokenizes each training sample EXACTLY like scripts/cpu_eval_train_v2.py
build_example (system + user + assistant, apply_chat_template, NO
truncation) and reports, per file, the full token length distribution and
how many rows would be truncated at each candidate MAX_LEN.

Files:
  v5 After : datasets/cpu_eval_train_after_v5_sample147.jsonl (147 rows)
  Before   : datasets/original_dataset.jsonl (147 rows, the seed set)

Writes evaluation/cpu_eval_v5_1024/preflight_maxlen.json.
"""
import json
import os

from transformers import AutoTokenizer

BASE = "models/Qwen2.5-0.5B-Instruct"
SYSTEM = "Kamu adalah asisten kesehatan berbahasa Indonesia."
CANDIDATES = [512, 1024, 1152, 1280]
FILES = {
    "v5_after": "datasets/cpu_eval_train_after_v5_sample147.jsonl",
    "before": "datasets/original_dataset.jsonl",
}


def full_len(row, tok):
    msgs = [{"role": "system", "content": SYSTEM},
            {"role": "user", "content": row["instruction"]},
            {"role": "assistant", "content": row["output"]}]
    return len(tok.apply_chat_template(
        msgs, tokenize=True, add_generation_prompt=False).input_ids)


def prompt_len(row, tok):
    msgs = [{"role": "system", "content": SYSTEM},
            {"role": "user", "content": row["instruction"]}]
    return len(tok.apply_chat_template(
        msgs, tokenize=True, add_generation_prompt=True).input_ids)


def main():
    tok = AutoTokenizer.from_pretrained(BASE)
    out = {"base": BASE, "candidates": CANDIDATES, "files": {}}
    for name, path in FILES.items():
        rows = [json.loads(l) for l in open(path, encoding="utf-8")]
        full = [full_len(r, tok) for r in rows]
        prom = [prompt_len(r, tok) for r in rows]
        full_sorted = sorted(full)
        n = len(full)
        entry = {
            "path": path,
            "n": n,
            "max_full": max(full),
            "mean_full": round(sum(full) / n, 1),
            "median_full": full_sorted[n // 2],
            "p95_full": full_sorted[int(n * 0.95)],
            "max_prompt": max(prom),
            "mean_prompt": round(sum(prom) / n, 1),
            "truncated_at": {str(m): sum(1 for x in full if x > m)
                             for m in CANDIDATES},
            # rows whose ANSWER tail would be cut: full > MAX_LEN means the
            # cut lands in the answer (prompt is at the front).
            "max_answer_tokens_cut_at_512": None,
        }
        out["files"][name] = entry
        print(f"{name} ({path}): n={n} max_full={entry['max_full']} "
              f"mean_full={entry['mean_full']} median={entry['median_full']} "
              f"p95={entry['p95_full']} max_prompt={entry['max_prompt']}")
        for m in CANDIDATES:
            print(f"  truncated at MAX_LEN={m}: "
                  f"{entry['truncated_at'][str(m)]}/{n}")
    # Decision: smallest candidate with 0/147 truncated on the v5 sample.
    v5_trunc = out["files"]["v5_after"]["truncated_at"]
    chosen = None
    for m in CANDIDATES:
        if v5_trunc[str(m)] == 0:
            chosen = m
            break
    out["chosen_max_len"] = chosen
    out["decision"] = (
        f"MAX_LEN={chosen} gives 0/147 truncated on v5 sample"
        if chosen else
        "NO candidate gives 0/147 truncated on v5 sample — raise MAX_LEN")
    print("DECISION:", out["decision"])
    os.makedirs("evaluation/cpu_eval_v5_1024", exist_ok=True)
    with open("evaluation/cpu_eval_v5_1024/preflight_maxlen.json", "w",
              encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    print("wrote evaluation/cpu_eval_v5_1024/preflight_maxlen.json")


if __name__ == "__main__":
    main()
