#!/usr/bin/env python3
"""Build demo/demo_data.json: held-out questions paired with original vs improved
answers, plus the before/after metric table.
Usage: python scripts/build_demo_data.py
Reads: datasets/held_out_eval.jsonl (questions), datasets/original_dataset.jsonl
       (original answers), datasets/improved_dataset.jsonl (improved answers),
       evaluation/independent_eval.json (metrics).
Writes: demo/demo_data.json
"""
import json

def load(path):
    return [json.loads(l) for l in open(path, encoding="utf-8")]

def main():
    held = load("datasets/held_out_eval.jsonl")
    orig = {r["instruction"]: r for r in load("datasets/original_dataset.jsonl")}
    impr = {r["instruction"]: r for r in load("datasets/improved_dataset.jsonl")}
    evals = json.load(open("evaluation/independent_eval.json", encoding="utf-8"))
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
    for h in held[:8]:
        q = h["instruction"]
        o = orig.get(q)
        i = impr.get(q)
        if o is None or i is None:
            continue
        examples.append({
            "question": q,
            "category": h.get("category", ""),
            "severity": h.get("severity", ""),
            "original": o["output"],
            "improved": i["output"],
        })
    out = {"metrics": metrics, "examples": examples}
    with open("demo/demo_data.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"wrote demo/demo_data.json: {len(examples)} examples, {len(metrics)} metrics")

if __name__ == "__main__":
    main()
