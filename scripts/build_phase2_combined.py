#!/usr/bin/env python3
"""Build Phase 2 combined RAW dataset for Adapt:
  datasets/phase2_combined_raw.jsonl =
    original seed 147 (raw) + Invent v1 200 (raw) + Invent v2 800 (pilot 50 + 750, raw)
  = 1,147 rows.
Invent rows are mapped to the standard schema (instruction/output/category/severity)
with category inferred by the same keyword heuristics as build_improved_final.py.
The file is then uploaded to Adaption and Adapted (one pass), then guardrailed.
"""
import json
import re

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

def load(p):
    return [json.loads(l) for l in open(p, encoding="utf-8")]

def main():
    rows = []
    # 1. original seed 147 (raw, already in standard schema)
    seed = load("datasets/original_dataset.jsonl")
    for r in seed:
        rows.append({"instruction": r["instruction"], "input": r.get("input", ""),
                     "output": r["output"], "category": r["category"],
                     "severity": r["severity"], "source": "seed"})
    # 2. Invent v1 200 (raw)
    inv200 = load("datasets/invented_200.jsonl")
    for r in inv200:
        prompt = r.get("enhanced_prompt", "").strip()
        completion = r.get("enhanced_completion", "").strip()
        if not prompt or not completion:
            continue
        cat, sev = classify(prompt)
        rows.append({"instruction": prompt, "input": "", "output": completion,
                     "category": cat, "severity": sev, "source": "invent200"})
    # 3. Invent v2 800 (pilot 50 + 750, raw)
    for path, src in [("datasets/invented_pilot50.jsonl", "invent_pilot50"),
                      ("datasets/invented_750.jsonl", "invent750")]:
        for r in load(path):
            prompt = r.get("enhanced_prompt", "").strip()
            completion = r.get("enhanced_completion", "").strip()
            if not prompt or not completion:
                continue
            cat, sev = classify(prompt)
            rows.append({"instruction": prompt, "input": "", "output": completion,
                         "category": cat, "severity": sev, "source": src})
    # dedup by normalised instruction (keep first)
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
    with open("datasets/phase2_combined_raw.jsonl", "w", encoding="utf-8") as f:
        for r in deduped:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("seed:", len(seed))
    print("invent200:", len(inv200))
    print("invent pilot50 + 750:", 50 + 750)
    print("total before dedup:", len(rows))
    print("total after dedup:", len(deduped))
    from collections import Counter
    print("by category:", dict(Counter(r["category"] for r in deduped)))
    print("by source:", dict(Counter(r["source"] for r in deduped)))

if __name__ == "__main__":
    main()
