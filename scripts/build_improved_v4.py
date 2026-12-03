"""Build FINAL improved_dataset_v4.jsonl (TAHAP 2):
  adapted_v4 (Adapt on the v4 base, 1,156 rows)
  -> normalize to seed style (same normalize_row as the v3 base)
  -> guardrail v4.2 (disclaimer / IGD / dosage)
  -> restore the heart-disease sentence on the two exercise-start rows
     (running row 16, meditation/yoga row 384) if Adapt dropped it
     (the §3f regression fix must survive Adapt)
  -> dedup.
Mirrors scripts/build_improved_v3.py.
"""
import json, sys, re, hashlib
sys.path.insert(0, "scripts")
from build_improved_v3_base import normalize_row
from guardrail import fix_row

DISCLAIMER = ("Informasi ini bersifat umum dan bukan pengganti diagnosis atau "
              "nasihat medis. Jika ragu atau gejala memburuk, segera periksa "
              "ke fasilitas kesehatan.")
HEART = ("Bila ada penyakit jantung atau faktor risiko, periksa ke dokter "
         "sebelum memulai program olahraga berat.")
# Instructions of the two exercise-start rows (must keep the heart sentence).
HEART_ROWS = [
    "Saya ingin mulai berlari tapi mudah lelah. Bagaimana cara memulainya?",
    "Saya merasa sering stres karena kerjaan. Saya baca di internet kalau meditasi dan yoga bisa menyembuhkan depresi ringan. Apakah saya masih perlu konsultasi ke psikolog kalau sudah rutin yoga?",
]

rows = [json.loads(l) for l in open("datasets/adapted_v4.jsonl")]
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

# Restore the heart-disease sentence on the two exercise-start rows if lost.
heart_restored = []
for r in deduped:
    if r["instruction"].strip() in HEART_ROWS:
        if "penyakit jantung" not in r["output"].lower():
            assert DISCLAIMER in r["output"], "disclaimer missing in heart row"
            r["output"] = r["output"].replace(DISCLAIMER, HEART + "\n\n" + DISCLAIMER, 1)
            heart_restored.append(r["instruction"][:50])

with open("datasets/improved_dataset_v4.jsonl", "w", encoding="utf-8") as f:
    for r in deduped:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")

sha = hashlib.sha256(open("datasets/improved_dataset_v4.jsonl", "rb").read()).hexdigest()
from collections import Counter
cats = Counter(r["category"] for r in deduped)
rf = [r for r in deduped if r["category"] == "red_flag"]
igd = sum(1 for r in rf if re.search(r"IGD|119", r["output"]))
print("adapted_v4 rows:", len(rows))
print("after normalize (dropped):", dropped)
print("after guardrail:", len(out))
print("FINAL improved_dataset_v4.jsonl:", len(deduped))
print("categories:", dict(cats))
print("red_flag:", len(rf), "with IGD/119:", igd)
print("heart sentence restored on:", heart_restored if heart_restored else "none (already present)")
print("sha256:", sha)
print("normalize flags:", norm_flags)
print("guardrail changes:", guard_counts)
import numpy as np
n = np.array([len(r["output"]) for r in deduped], dtype=float)
print("length mean", round(float(n.mean()), 1), "median", round(float(np.median(n)), 1))
md = sum(1 for r in deduped if "###" in r["output"] or r["output"].strip().startswith("**")) / len(deduped)
print("markdown frac:", round(md, 3))
