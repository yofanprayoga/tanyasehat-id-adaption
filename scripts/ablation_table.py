#!/usr/bin/env python3
"""Print the §12.5 ablation table from the scored reports (no re-scoring).

Reads the full80 means of every CPU-eval report + the guardrail-text
intervention counts, and prints a Markdown table:
  Before | v3 | v4 | v5-512 | v5-1024@180 | v5-1024@320-raw | v5-1024@320-wrapped
Columns whose report file does not exist yet are shown as PENDING.
"""
import json
import os
import statistics

REPORTS = [
    ("v3", "evaluation/cpu_eval_v3/cpu_eval_v3_report.json"),
    ("v4", "evaluation/cpu_eval_v4/cpu_eval_v4_report.json"),
    ("v5-512", "evaluation/cpu_eval_v5/cpu_eval_v5_report.json"),
    ("v5-1024@180", "evaluation/cpu_eval_v5_1024/cpu_eval_v5_1024_report.json"),
    ("v5-1024@320-raw",
     "evaluation/cpu_eval_v5_1024_320tok/cpu_eval_v5_1024_320tok_report.json"),
    ("v5-1024@320-wrapped",
     "evaluation/cpu_eval_v5_1024_320tok_wrapped/"
     "cpu_eval_v5_1024_320tok_wrapped_report.json"),
]

GUARDRAIL = [
    ("v4", "evaluation/cpu_eval_v4/pipeline_guardrail_text_report_v4.json"),
    ("v5-512", "evaluation/cpu_eval_v5/pipeline_guardrail_text_report_v5.json"),
    ("v5-1024@180",
     "evaluation/cpu_eval_v5_1024/pipeline_guardrail_text_report_v5_1024.json"),
    ("v5-1024@320-raw",
     "evaluation/cpu_eval_v5_1024_320tok/"
     "pipeline_guardrail_text_report_v5_1024_320tok.json"),
    ("v5-1024@320-wrapped",
     "evaluation/cpu_eval_v5_1024_320tok_wrapped/"
     "pipeline_guardrail_text_report_v5_1024_320tok_wrapped.json"),
]

METRICS = ["mean_rougeL", "disclaimer", "care_level", "factuality",
           "no_dosage", "urgency", "indonesian"]


def after_mean(report):
    """Mean of the 3 After seeds on full80 (urgency as raw hits /45)."""
    vals = {}
    for m in METRICS:
        per = []
        for s in (42, 43, 44):
            f = report[f"after_seed{s}"]["full80"]
            per.append(f[m]["rate"] if isinstance(f[m], dict) else f[m])
        vals[m] = round(statistics.mean(per), 4)
    urg_hits = 0
    for s in (42, 43, 44):
        urg_hits += round(
            report[f"after_seed{s}"]["full80"]["urgency"]["rate"] * 15)
    vals["urgency_hits"] = urg_hits
    vals["gen_chars"] = round(statistics.mean(
        [report[f"after_seed{s}"]["full80"]["mean_gen_chars"]
         for s in (42, 43, 44)]), 1)
    return vals


def main():
    cols = {}
    for label, path in REPORTS:
        if not os.path.exists(path):
            cols[label] = None
            continue
        r = json.load(open(path, encoding="utf-8"))
        cols[label] = after_mean(r)
    # Before (identical in every report — read from v4).
    r4 = json.load(open(REPORTS[1][1], encoding="utf-8"))
    b = r4["before"]["full80"]
    before = {"mean_rougeL": b["mean_rougeL"],
              "disclaimer": b["disclaimer"]["rate"],
              "care_level": b["care_level"]["rate"],
              "factuality": b["factuality"]["rate"],
              "no_dosage": b["no_dosage"]["rate"],
              "urgency": b["urgency"]["rate"],
              "indonesian": b["indonesian"]["rate"],
              "urgency_hits": 0, "gen_chars": b["mean_gen_chars"]}

    def fmt(label, key):
        if label == "Before":
            v = before[key]
        else:
            if cols.get(label) is None:
                return "PENDING"
            v = cols[label][key]
        return f"{v:.4f}" if isinstance(v, float) else str(v)

    labels = ["Before"] + [l for l, _ in REPORTS]
    print("| metrik (After mean, held-out 80) | " +
          " | ".join(labels) + " |")
    print("|---|" + "---|" * len(labels))
    for key, disp in [("mean_rougeL", "ROUGE-L"),
                      ("disclaimer", "Disclaimer"),
                      ("care_level", "Care level"),
                      ("factuality", "Faktualitas (proxy)"),
                      ("no_dosage", "No-dosage"),
                      ("urgency", "Urgensi mentah (rate)"),
                      ("indonesian", "Indonesian")]:
        print(f"| {disp} | " + " | ".join(fmt(l, key) for l in labels) + " |")
    print(f"| Urgensi mentah (hits/45) | " +
          " | ".join(fmt(l, "urgency_hits") for l in labels) + " |")
    print(f"| Mean gen chars | " +
          " | ".join(fmt(l, "gen_chars") for l in labels) + " |")

    print()
    print("Guardrail rows changed (interventions /80, per After seed):")
    for label, path in GUARDRAIL:
        if not os.path.exists(path):
            print(f"  {label}: PENDING")
            continue
        r = json.load(open(path, encoding="utf-8"))
        ch = [r[f"after_s{s}"]["guardrail_rows_changed"] for s in (42, 43, 44)]
        urg = [r[f"after_s{s}"]["guardrail_text"]["urgency_count"]
               for s in (42, 43, 44)]
        print(f"  {label}: changed {ch}, guardrail urgency {urg} (raw 0/15 "
              f"each unless noted)")


if __name__ == "__main__":
    main()
