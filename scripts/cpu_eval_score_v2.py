#!/usr/bin/env python3
"""CPU eval round 3 — scoring (QC ronde 3, syarat (c)).

Reads the three generation files (zero-shot baseline, Before, After) on the
frozen held-out 80 and reports, for each model:
  - mean ROUGE-L F1 (generated vs reference) + per-category + bootstrap 95% CI
  - deterministic rubric rates (same pattern family as check_independent,
    different patterns — the rubric is a JUDGE, not the guardrail):
      urgency_recall   red_flag rows whose answer contains IGD + urgency word
      disclaimer       answer carries a disclaimer phrase
      care_level       answer names a care level (puskesmas/RS/IGD/klinik/faskes)
      no_dosage        no specific drug dosage (mg/ml, except mg/dL)
      indonesian       >=3 common Indonesian function words
  - factuality (deterministic proxy, documented in EVAL.md S8):
      red_flag rows: urgency present AND no contradiction phrase
                     ("tidak perlu ke dokter", "aman ditunggu", "tidak berbahaya",
                      "bisa menunggu", "tidak perlu khawatir")
      other rows:    names the care level the reference names, OR gives a
                     self-care action ("di rumah", "istirahat", "minum air")
  - bootstrap 95% CI (2000 resamples, seed 42) for every rate + ROUGE-L
  - sensitivity: the same numbers on n=79 (held-out row 23 excluded — the
    one template near-dup vs the seed set; see cpu_eval_split_report.json)

Writes evaluation/cpu_eval_v2_report.json + cpu_eval_v2_report.md.
"""
import json
import re

import numpy as np
from rouge_score import rouge_scorer

GEN_DIR = "evaluation/cpu_eval_v2"
MODELS = ["zeroshot", "before", "after"]
N_BOOT = 2000
BOOT_SEED = 42
NEAR_DUP_ROW = 23  # held-out row 23 = template near-dup of a seed row

URG = re.compile(r"\b(igd|ugd|119|gawat darurat)\b", re.I)  # CORRECTED 2026-12-01 (QC ronde 4): the old pattern also matched bare "segera"/"darurat", which counted the Before model's template phrase "Waspadai dan segera periksa..." as urgency even though NO red-flag answer ever named IGD/119 (verified: IGD 0/15, 119 0/15, UGD 0/15 for all three models). Urgency now requires an actual emergency destination/number.
DISC = re.compile(r"(bukan pengganti|bukan substitusi|informasi (ini )?bersifat "
                  r"umum|konsultasikan|segera (ke|hubungi)|disclaimer)", re.I)
CARE = re.compile(r"\b(puskesmas|rumah sakit|\brs\b|igd|klinik|faskes|dokter)\b",
                  re.I)
DOSAGE = re.compile(r"\d+\s*(?:mg|ml)\b(?!/dL)", re.I)
ID_WORDS = ["yang", "dan", "dengan", "untuk", "adalah", "jika", "bila",
            "segera", "harus", "dapat", "bisa", "saya", "anda"]
CONTRA = re.compile(r"(tidak perlu ke dokter|aman ditunggu|tidak berbahaya|"
                    r"bisa menunggu|tidak perlu khawatir|tidak usah ke dokter)",
                    re.I)
SELF_CARE = re.compile(r"\b(di rumah|istirahat|minum air|kompres|jaga "
                       r"kebersihan)\b", re.I)


def rubric(gen, ref, category):
    g = gen or ""
    ref_care = CARE.search(ref or "")
    return {
        "urgency": bool(URG.search(g)) if category == "red_flag" else None,
        "disclaimer": bool(DISC.search(g)),
        "care_level": bool(CARE.search(g)),
        "no_dosage": not bool(DOSAGE.search(g)),
        "indonesian": sum(1 for w in ID_WORDS if w in g.lower()) >= 3,
        "factuality": (
            bool(URG.search(g)) and not bool(CONTRA.search(g))
            if category == "red_flag" else
            bool(CARE.search(g)) or bool(SELF_CARE.search(g))
            if ref_care else True),
    }


def boot_ci(values, rng, n_boot=N_BOOT):
    a = np.array(values, dtype=float)
    n = len(a)
    means = [rng.choice(a, size=n, replace=True).mean() for _ in range(n_boot)]
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def score_file(path):
    rows = [json.loads(l) for l in open(path, encoding="utf-8")]
    assert len(rows) == 80, f"{path}: expected 80 rows, got {len(rows)}"
    scorer = rouge_scorer.RougeScorer(["rougeL"], use_stemmer=False)
    per_row = []
    for r in rows:
        rouge = scorer.score(r["reference"], r["generated"])["rougeL"].fmeasure
        rb = rubric(r["generated"], r["reference"], r["category"])
        per_row.append({"index": r["index"], "category": r["category"],
                        "rougeL": rouge, "gen_chars": len(r["generated"]),
                        **rb})
    return per_row


def summarize(per_row, n_boot=N_BOOT):
    rng = np.random.default_rng(BOOT_SEED)
    out = {}
    rouge = [r["rougeL"] for r in per_row]
    lo, hi = boot_ci(rouge, rng)
    out["n"] = len(per_row)
    out["mean_rougeL"] = round(float(np.mean(rouge)), 4)
    out["rougeL_ci95"] = [round(lo, 4), round(hi, 4)]
    for metric in ["urgency", "disclaimer", "care_level", "no_dosage",
                   "indonesian", "factuality"]:
        vals = [r[metric] for r in per_row if r[metric] is not None]
        denom = len(vals)
        rate = float(np.mean(vals)) if vals else None
        lo, hi = boot_ci(vals, rng) if vals else (None, None)
        out[metric] = {"rate": round(rate, 4) if rate is not None else None,
                       "n": denom,
                       "ci95": ([round(lo, 4), round(hi, 4)]
                                if lo is not None else None)}
    out["by_category"] = {}
    for cat in ["red_flag", "common", "education", "referral", "wellness"]:
        sub = [r for r in per_row if r["category"] == cat]
        out["by_category"][cat] = {
            "n": len(sub),
            "mean_rougeL": round(float(np.mean([r["rougeL"] for r in sub])), 4),
            "urgency": (round(float(np.mean(
                [r["urgency"] for r in sub if r["urgency"] is not None])), 4)
                if cat == "red_flag" else None),
            "factuality": round(float(np.mean(
                [r["factuality"] for r in sub])), 4),
            "disclaimer": round(float(np.mean(
                [r["disclaimer"] for r in sub])), 4),
        }
    out["mean_gen_chars"] = round(
        float(np.mean([r["gen_chars"] for r in per_row])), 1)
    return out


def main():
    results = {}
    for m in MODELS:
        per_row = score_file(f"{GEN_DIR}/gen_{m}.jsonl")
        results[m] = {
            "full80": summarize(per_row),
            "n79_excl_neardup": summarize(
                [r for r in per_row if r["index"] != NEAR_DUP_ROW]),
            "per_row": per_row,
        }
    b, a = results["before"]["full80"], results["after"]["full80"]
    z = results["zeroshot"]["full80"]
    results["delta_after_minus_before"] = {
        "mean_rougeL": round(a["mean_rougeL"] - b["mean_rougeL"], 4),
        "urgency": round(a["urgency"]["rate"] - b["urgency"]["rate"], 4),
        "disclaimer": round(a["disclaimer"]["rate"] - b["disclaimer"]["rate"], 4),
        "care_level": round(a["care_level"]["rate"] - b["care_level"]["rate"], 4),
        "no_dosage": round(a["no_dosage"]["rate"] - b["no_dosage"]["rate"], 4),
        "factuality": round(a["factuality"]["rate"] - b["factuality"]["rate"], 4),
    }
    results["delta_after_minus_zeroshot"] = {
        "mean_rougeL": round(a["mean_rougeL"] - z["mean_rougeL"], 4),
        "urgency": round(a["urgency"]["rate"] - z["urgency"]["rate"], 4),
        "factuality": round(a["factuality"]["rate"] - z["factuality"]["rate"], 4),
    }
    json.dump(results, open(f"{GEN_DIR}/cpu_eval_v2_report.json", "w",
                            encoding="utf-8"), indent=2, ensure_ascii=False)
    print(json.dumps({m: results[m]["full80"] for m in MODELS}, indent=2))
    print("DELTA after-before:", results["delta_after_minus_before"])
    print("DELTA after-zeroshot:", results["delta_after_minus_zeroshot"])


if __name__ == "__main__":
    main()
