#!/usr/bin/env python3
"""Build demo/demo_data.json: seed questions paired with original vs improved
(guarded v5) answers, plus the before/after metric table.
Usage: python scripts/build_demo_data.py
Reads: datasets/original_dataset.jsonl (original answers),
       datasets/improved_dataset_v5.jsonl (guarded v5 answers, matched by
       instruction prefix),
       evaluation/independent_eval_v5.json (metrics).
Writes: demo/demo_data.json
"""
import json

def load(path):
    return [json.loads(l) for l in open(path, encoding="utf-8")]

def main():
    orig = load("datasets/original_dataset.jsonl")
    v5_rows = load("datasets/improved_dataset_v5.jsonl")
    evals = json.load(open("evaluation/independent_eval_v5.json", encoding="utf-8"))
    a, b = evals[0], evals[1]
    metric_labels = {
        "red_flag_urgency": "Red-flag urgency",
        "no_dosage": "No drug dosage",
        "disclaimer": "Disclaimer",
        "indonesian": "Indonesian",
        "care_level_named": "Care level named",
        "watch_list": "Watch-list",
        "share_output_ge_300": "Output ≥300 chars",
        "diversity_first8": "Instruction diversity",
    }
    metrics = {}
    for k, label in metric_labels.items():
        va, vb = a.get(k), b.get(k)
        if va is None or vb is None:
            continue
        metrics[label] = {
            "before": round(va, 3),
            "after": round(vb, 3),
            "delta": round(vb - va, 3),
        }
    examples = []
    # pick a spread: 2 red_flag, 2 common, 2 education, 1 referral, 1 wellness
    want = {"red_flag": 2, "common": 2, "education": 2, "referral": 1, "wellness": 1}
    got = {}
    for o in orig:
        cat = o.get("category", "")
        if got.get(cat, 0) >= want.get(cat, 0):
            continue
        q = o["instruction"].strip()
        key = q[:35].lower()
        g = next(
            (r for r in v5_rows if key in r["instruction"].lower() and r["output"][:1].isupper()),
            None,
        )
        if g is None:
            continue
        examples.append({
            "question": q,
            "category": cat,
            "severity": o.get("severity", ""),
            "original": o["output"],
            "improved": g["output"],
        })
        got[cat] = got.get(cat, 0) + 1
        if len(examples) >= 8:
            break
    out = {"metrics": metrics, "examples": examples}
    with open("demo/demo_data.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"wrote demo/demo_data.json: {len(examples)} examples, {len(metrics)} metrics")

if __name__ == "__main__":
    main()
