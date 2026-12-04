#!/usr/bin/env python3
"""Build FINAL datasets/improved_dataset_v5.jsonl (submission, final).

  adapted_v5 (Full Adapt v5 on the recipe-applied input, 1,148 rows,
  score 9.5 Grade A)
  -> normalize_row_fixed (seed style, truncate_clean — NEVER mid-word;
     mirrors build_improved_v4.py but uses the FIXED normalize from
     build_improved_v5_base, NOT the buggy v3 normalize_row)
  -> guardrail (disclaimer / IGD / dosage)
  -> dedup
  -> restore the heart-disease sentence on the two exercise-start rows
     if Adapt dropped it (the §3f regression fix must survive Adapt)

Naming (v4 convention): the FINAL improved dataset is
datasets/improved_dataset_v5.jsonl. The recipe-applied Adapt INPUT lives
at datasets/improved_dataset_v5_pre_adapt.jsonl (renamed, sha256
734437ea... — the exact file fed to Adapt).

Usage: python3 scripts/build_improved_v5_final.py
"""
import hashlib
import json
import re
import sys
from collections import Counter

sys.path.insert(0, "scripts")
# project root (for the production tanyasehat package) — the script runs
# as scripts/..., so the root is not on sys.path by default
sys.path.insert(0, ".")
# FIXED normalize + its helpers (seed-style reassembly with truncate_clean).
# NOTE: we do NOT use normalize_row_fixed's pregnancy-drop here. All 14
# rows it would drop are FALSE POSITIVES: the pregnancy/menopause terms
# refer to the MOTHER or to breastfeeding (legitimate — e.g. a 3yo with
# diarrhea told to 'teruskan menyusui', a postpartum mother asking about
# herself), NOT to a child being pregnant. The enhanced_completion in
# several rows explicitly clarifies the complaint belongs to the mother.
# Dropping them would lose 14 good rows including 1 red_flag (row 305).
# The v5_base already filtered real mismatches; the final keeps all 1,148.
from build_improved_v5_base import (  # noqa: E402
    normalize_row_fixed, strip_md, WRONG_NUMBERS, is_child_row, ASPIRIN,
    clean_bullets, first_sentences, truncate_clean, DISCLAIMER as BASE_DISCLAIMER,
)
# production guardrail (tanyasehat/) — protects fluid/food volumes FIRST,
# unlike the older scripts/guardrail.py that v4 used. Same fix_row contract.
from tanyasehat.guardrail import fix_row  # noqa: E402


def normalize_no_drop(row):
    """normalize_row_fixed WITHOUT the child+pregnancy drop (see note
    above). Returns (new_row, flags); never returns None."""
    flags = []
    out_text = row["output"]
    out_text = strip_md(out_text)
    if WRONG_NUMBERS.search(out_text):
        out_text = WRONG_NUMBERS.sub("119", out_text)
        flags.append("emergency_number_fixed")
    if is_child_row(row["instruction"]) and ASPIRIN.search(out_text):
        sents = re.split(r"(?<=[.!?])\s+", out_text)
        kept = [s for s in sents if not ASPIRIN.search(s)]
        if len(kept) < len(sents):
            out_text = " ".join(kept)
            flags.append("aspirin_for_child_removed")
    actions, warnings = clean_bullets(out_text)
    intro = first_sentences(out_text)
    if len(intro) < 40:
        intro = truncate_clean(re.sub(r"\s+", " ", out_text).strip(), 300)
    parts = [intro]
    if actions:
        parts.append("Yang bisa dilakukan di rumah:")
        parts.extend("- " + a for a in actions)
    if warnings:
        parts.append("Waspadai dan segera periksa jika muncul:")
        parts.extend("- " + w for w in warnings)
    if row["category"] == "red_flag":
        parts.append("Jika ada salah satu tanda di atas, SEGERA ke IGD rumah "
                     "sakit terdekat atau hubungi 119. Jangan menunggu sampai "
                     "besok dan jangan berkendara sendiri.")
    else:
        parts.append("Bila ada tanda di atas, periksa ke puskesmas atau dokter.")
    parts.append(BASE_DISCLAIMER)
    new_text = "\n\n".join(parts)
    new_row = dict(row)
    new_row["output"] = new_text
    return new_row, flags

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

rows = [json.loads(l) for l in open("datasets/adapted_v5.jsonl")]
out, dropped, guard_counts = [], 0, {}
norm_flags = {}
for r in rows:
    completion = (r.get("enhanced_completion") or r.get("output") or "").strip()
    row = {"instruction": r.get("instruction") or r.get("prompt") or "",
           "input": r.get("input") or "",
           "output": completion,
           "category": r.get("category") or "common",
           "severity": r.get("severity") or "info"}
    new_row, flags = normalize_no_drop(row)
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

with open("datasets/improved_dataset_v5.jsonl", "w", encoding="utf-8") as f:
    for r in deduped:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")

sha = hashlib.sha256(open("datasets/improved_dataset_v5.jsonl", "rb").read()).hexdigest()
cats = Counter(r["category"] for r in deduped)
rf = [r for r in deduped if r["category"] == "red_flag"]
igd = sum(1 for r in rf if re.search(r"IGD|119", r["output"]))
print("adapted_v5 rows:", len(rows))
print("after normalize (dropped):", dropped, "(no-drop variant; 14 pregnancy-drop false positives kept)")
print("after guardrail:", len(out))
print("FINAL improved_dataset_v5.jsonl:", len(deduped))
print("categories:", dict(cats))
print("red_flag:", len(rf), "with IGD/119:", igd)
print("heart sentence restored on:", heart_restored if heart_restored else "none (already present)")
print("sha256:", sha)
print("normalize flags:", norm_flags)
print("guardrail changes:", guard_counts)
import statistics
n = [len(r["output"]) for r in deduped]
print("output length mean %.1f median %.1f" % (statistics.mean(n), statistics.median(n)))
md = sum(1 for r in deduped if "###" in r["output"] or r["output"].strip().startswith("**")) / len(deduped)
print("markdown frac:", round(md, 3))
