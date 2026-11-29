#!/usr/bin/env python3
"""Build Phase 2 final improved dataset v2:
  datasets/improved_dataset_v2.jsonl =
    adapted Phase 2 (1,147 rows) -> guardrail v3 -> dedup.
Uses enhanced_completion as the output (enhanced_prompt is None in all rows,
so the original instruction is kept).
"""
import json
import re
from guardrail import fix_row

def load(p):
    return [json.loads(l) for l in open(p, encoding="utf-8")]

def main():
    adapted = load("datasets/adapted_phase2.jsonl")
    rows = []
    guard_counts = {}
    for r in adapted:
        prompt = (r.get("enhanced_prompt") or r.get("instruction") or "").strip()
        completion = (r.get("enhanced_completion") or r.get("output") or "").strip()
        if not prompt or not completion:
            continue
        row = {"instruction": prompt, "input": r.get("input", "") or "",
               "output": completion, "category": r.get("category", "common"),
               "severity": r.get("severity", "routine")}
        fixed, changes = fix_row(row)
        for c in changes:
            guard_counts[c] = guard_counts.get(c, 0) + 1
        rows.append(fixed)
    # dedup by normalised instruction
    def norm(s):
        return re.sub(r"\s+", " ", s.lower().strip())
    seen = set()
    deduped = []
    for r in rows:
        n = norm(r["instruction"])
        if n in seen:
            continue
        seen.add(n)
        deduped.append(r)
    with open("datasets/improved_dataset_v2.jsonl", "w", encoding="utf-8") as f:
        for r in deduped:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("adapted rows in:", len(adapted))
    print("after guardrail:", len(rows))
    print("FINAL improved_dataset_v2.jsonl:", len(deduped))
    print("guardrail changes:", guard_counts)
    from collections import Counter
    print("by category:", dict(Counter(r["category"] for r in deduped)))
    print("by severity:", dict(Counter(r["severity"] for r in deduped)))

if __name__ == "__main__":
    main()
