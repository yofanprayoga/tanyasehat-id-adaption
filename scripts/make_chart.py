#!/usr/bin/env python3
"""Generate before/after comparison chart from evaluation/independent_eval.json.
Reads the two-result JSON written by scripts/evaluate_independent.py and draws a
grouped bar chart (original vs improved) for the share-based metrics.
Requires matplotlib (pip install matplotlib). Output: evaluation/before_after.png
"""
import json
import sys

METRICS = [
    ("red_flag_urgency", "Red-flag urgency"),
    ("no_dosage", "No drug dosage"),
    ("disclaimer", "Disclaimer"),
    ("indonesian", "Indonesian"),
    ("care_level_named", "Care level named"),
    ("watch_list", "Watch-list"),
    ("share_output_ge_300", "Output ≥300 chars"),
    ("diversity_first8", "Instruction diversity"),
]

def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "evaluation/independent_eval.json"
    results = json.load(open(path, encoding="utf-8"))
    if len(results) < 2:
        print("need 2 results (original + improved) in", path)
        sys.exit(1)
    a, b = results[0], results[1]
    labels = [t for _, t in METRICS]
    va = [a[k] if a[k] is not None else 0 for k, _ in METRICS]
    vb = [b[k] if b[k] is not None else 0 for k, _ in METRICS]

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    x = np.arange(len(labels))
    w = 0.38
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.bar(x - w / 2, va, w, label="Original (seed)")
    ax.bar(x + w / 2, vb, w, label="Improved (Adaption)")
    ax.set_ylabel("Share (0–1)")
    ax.set_title("TanyaSehat-ID — independent evaluation, before vs after")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=28, ha="right")
    ax.set_ylim(0, 1.05)
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    out = "evaluation/before_after.png"
    fig.savefig(out, dpi=150)
    print("saved", out)

if __name__ == "__main__":
    main()
