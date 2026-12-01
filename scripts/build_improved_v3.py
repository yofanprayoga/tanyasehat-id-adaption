"""Build FINAL improved_dataset_v3.jsonl (QC ronde 4, langkah 3):
  adapted_v3 (Adapt on the v3 base, 1,109 rows)
  -> normalize to seed style (same normalize_row as the v3 base)
  -> guardrail v4.2 (disclaimer / IGD / dosage)
  -> dedup.
The Adapt re-introduces markdown + length, so the normalization runs AGAIN
on the Adapt output. Order: normalize first (format), guardrail second
(safety invariants), because the guardrail appends the standard disclaimer
and the IGD directive in plain text.
"""
import json, sys
sys.path.insert(0, "scripts")
from build_improved_v3_base import normalize_row
from guardrail import fix_row

rows = [json.loads(l) for l in open("datasets/adapted_v3.jsonl")]
out, dropped, guard_counts = [], 0, {}
norm_flags = {}
for r in rows:
    completion = (r.get("enhanced_completion") or r.get("output") or "").strip()
    row = {"instruction": r.get("instruction") or r.get("prompt") or "",
           "input": r.get("input") or "",
           "output": completion,
           "category": r.get("category") or "common",
           "severity": r.get("severity") or "info"}
    new_row, flags = normalize_row(row)
    if new_row is None:
        dropped += 1
        continue
    for f in flags:
        norm_flags[f] = norm_flags.get(f, 0) + 1
    # guardrail v4.2 on the normalized row
    fixed, changes = fix_row(new_row)
    for c in changes:
        guard_counts[c] = guard_counts.get(c, 0) + 1
    out.append(fixed)

# dedup by (instruction, output)
seen, deduped = set(), []
for r in out:
    k = (r["instruction"].strip().lower(), r["output"].strip().lower())
    if k in seen:
        continue
    seen.add(k)
    deduped.append(r)

with open("datasets/improved_dataset_v3.jsonl", "w", encoding="utf-8") as f:
    for r in deduped:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")

import hashlib
sha = hashlib.sha256(open("datasets/improved_dataset_v3.jsonl", "rb").read()).hexdigest()
print("adapted_v3 rows:", len(rows))
print("after normalize (dropped):", dropped)
print("after guardrail:", len(out))
print("FINAL improved_dataset_v3.jsonl:", len(deduped))
print("sha256:", sha)
print("normalize flags:", norm_flags)
print("guardrail changes:", guard_counts)
import numpy as np
n = np.array([len(r["output"]) for r in deduped], dtype=float)
print("length mean", round(float(n.mean()), 1), "median", round(float(np.median(n)), 1),
      "p25", round(float(np.percentile(n, 25)), 1), "p75", round(float(np.percentile(n, 75)), 1))
md = sum(1 for r in deduped if "###" in r["output"] or r["output"].strip().startswith("**")) / len(deduped)
print("markdown frac:", round(md, 3))
