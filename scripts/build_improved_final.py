#!/usr/bin/env python3
"""Build the final improved dataset:
  datasets/improved_dataset.jsonl = guarded adapted seed (147) + guarded Invent rows (200)
Invent rows are mapped to the standard schema (instruction/output/category/severity)
with category inferred by keyword heuristics, then passed through the guardrail.
"""
import json
import re
from guardrail import fix_row

RED = re.compile(r"(nyeri dada|sesak|stroke|wajah mencong|perdarahan|pingsan|kejang|tidak sadar|muntah darah|sengatan listrik|darurat|gawat|tidak bisa bernapas|hilang kesadaran|lemas sebelah|bicara pelo|nyeri perut hebat|demam tinggi.*kejang|patah tulang|luka bakar)", re.I)
REFERRAL = re.compile(r"(bpjs|rujukan|puskesmas|biaya|asuransi|kartu sehat|faskes|rsud|rumah sakit.*rujuk|daftar.*berobat)", re.I)
EDUCATION = re.compile(r"(mencegah|pencegahan|vaksin|imunisasi|edukasi|penjelasan|apa itu|mengapa|bagaimana cara.*mencegah|kronis|hipertensi|diabetes|kolesterol|asma)", re.I)
WELLNESS = re.compile(r"(gaya hidup|pola makan|olahraga|tidur|stres|diet|sehat.*tubuh|vitamin|kebugaran|merokok|alkohol)", re.I)

def classify(prompt):
    if RED.search(prompt):
        return "red_flag", "emergency"
    if REFERRAL.search(prompt):
        return "referral", "routine"
    if EDUCATION.search(prompt):
        return "education", "info"
    if WELLNESS.search(prompt):
        return "wellness", "info"
    return "common", "routine"

def main():
    # 1. guarded adapted seed (already built)
    seed = [json.loads(l) for l in open("datasets/improved_seed_guarded.jsonl", encoding="utf-8")]
    # 2. Invent rows -> standard schema + guardrail
    invent = [json.loads(l) for l in open("datasets/invented_200.jsonl", encoding="utf-8")]
    invent_rows = []
    guard_counts = {}
    for r in invent:
        prompt = r.get("enhanced_prompt", "").strip()
        completion = r.get("enhanced_completion", "").strip()
        if not prompt or not completion:
            continue
        cat, sev = classify(prompt)
        row = {"instruction": prompt, "input": "", "output": completion, "category": cat, "severity": sev}
        fixed, changes = fix_row(row)
        for c in changes:
            guard_counts[c] = guard_counts.get(c, 0) + 1
        invent_rows.append(fixed)
    final = seed + invent_rows
    with open("datasets/improved_dataset.jsonl", "w", encoding="utf-8") as f:
        for r in final:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("seed (guarded):", len(seed))
    print("invent (guarded):", len(invent_rows))
    print("FINAL improved_dataset.jsonl:", len(final))
    print("invent guardrail changes:", guard_counts)
    cats = {}
    for r in final:
        cats[r["category"]] = cats.get(r["category"], 0) + 1
    print("by category:", cats)

if __name__ == "__main__":
    main()
