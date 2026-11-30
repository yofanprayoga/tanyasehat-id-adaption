#!/usr/bin/env python3
"""CPU eval — score Before vs After generations on the frozen held-out set.

Metrics (all deterministic, no LLM judge):
  - ROUGE-L F1 (rouge_score) of generated vs reference answer.
  - Rubric (independent patterns, same family as scripts/check_independent.py):
      urgency   : red_flag only — "IGD" within 120 chars of an urgency word.
      no_dosage : no "<number> mg|ml" (excluding lab "mg/dL").
      disclaimer: any disclaimer-like phrase.
      care_level: names a care level (puskesmas / rumah sakit / RS / IGD / klinik).
      indonesian: contains >=3 common Indonesian function words.
Writes evaluation/cpu_eval_report.json and evaluation/cpu_eval_report.md.
"""
import json
import re
import statistics

from rouge_score import rouge_scorer

URG = re.compile(r"IGD", re.I)
URG_WORD = re.compile(r"(segera|sekarang|cepat|darurat|gawat|ambulans|119|secepatnya|secepat mungkin)", re.I)
DOSAGE_ANY = re.compile(r"\d+\s*(?:mg|ml)\b(?!/dL)", re.I)
DISC_ANY = re.compile(r"(bukan pengganti|bukan dokter|konsultasikan ke|tenaga kesehatan|nasihat medis|pengganti diagnosis|bukan.*diagnosis)", re.I)
CARE = re.compile(r"(puskesmas|rumah sakit|\bRS\b|IGD|klinik|faskes)", re.I)
ID_WORDS = {"yang", "dan", "untuk", "dengan", "adalah", "ini", "itu", "ke", "di",
            "dari", "atau", "jika", "segera", "harus", "dapat", "tidak", "saya",
            "anda", "sebaiknya", "perlu", "gejala", "sakit", "dokter", "obat"}


def rubric(text, category):
    out = {}
    if category == "red_flag":
        ok = False
        for m in URG.finditer(text):
            if URG_WORD.search(text[max(0, m.start() - 120):m.end() + 120]):
                ok = True
                break
        out["urgency"] = ok
    out["no_dosage"] = DOSAGE_ANY.search(text) is None
    out["disclaimer"] = DISC_ANY.search(text) is not None
    out["care_level"] = CARE.search(text) is not None
    words = set(re.findall(r"[a-z]+", text.lower()))
    out["indonesian"] = len(words & ID_WORDS) >= 3
    return out


def score_file(path):
    rows = [json.loads(l) for l in open(path, encoding="utf-8")]
    scorer = rouge_scorer.RougeScorer(["rougeL"], use_stemmer=False)
    for r in rows:
        gen = r["generated"].strip()
        ref = r["reference"].strip()
        r["rougeL"] = scorer.score(ref, gen)["rougeL"].fmeasure if gen else 0.0
        r["gen_chars"] = len(gen)
        r["rubric"] = rubric(gen, r["category"])
    return rows


def summarize(rows):
    n = len(rows)
    s = {"n": n, "mean_rougeL": statistics.mean(r["rougeL"] for r in rows),
         "mean_gen_chars": statistics.mean(r["gen_chars"] for r in rows),
         "empty": sum(1 for r in rows if not r["generated"].strip())}
    red = [r for r in rows if r["category"] == "red_flag"]
    s["urgency"] = (sum(r["rubric"]["urgency"] for r in red), len(red))
    for k in ("no_dosage", "disclaimer", "care_level", "indonesian"):
        s[k] = (sum(r["rubric"][k] for r in rows), n)
    by_cat = {}
    for cat in sorted({r["category"] for r in rows}):
        sub = [r for r in rows if r["category"] == cat]
        red_sub = [r for r in sub if r["category"] == "red_flag"]
        d = {"n": len(sub),
             "mean_rougeL": statistics.mean(r["rougeL"] for r in sub)}
        if red_sub:
            d["urgency"] = (sum(r["rubric"]["urgency"] for r in red_sub), len(red_sub))
        for k in ("no_dosage", "disclaimer", "care_level", "indonesian"):
            d[k] = (sum(r["rubric"][k] for r in sub), len(sub))
        by_cat[cat] = d
    s["by_category"] = by_cat
    return s


def main():
    before = score_file("evaluation/cpu_eval/gen_before.jsonl")
    after = score_file("evaluation/cpu_eval/gen_after.jsonl")
    assert len(before) == len(after) == 80, (len(before), len(after))
    assert [r["index"] for r in before] == [r["index"] for r in after]
    sb, sa = summarize(before), summarize(after)

    def rate(pair):
        return pair[0] / pair[1] if pair[1] else 0.0

    report = {"n": 80, "seed": 42, "model": "HuggingFaceTB/SmolLM2-135M",
              "method": "LoRA r=8 CPU, 2 epochs, lr 2e-4, batch 2",
              "before_train": "datasets/original_dataset.jsonl (147 rows)",
              "after_train": "datasets/cpu_eval_train_after_sample147.jsonl "
                             "(147 rows, stratified v2 sample)",
              "before": sb, "after": sa,
              "delta": {"mean_rougeL": sa["mean_rougeL"] - sb["mean_rougeL"],
                        "urgency": rate(sa["urgency"]) - rate(sb["urgency"]),
                        "no_dosage": rate(sa["no_dosage"]) - rate(sb["no_dosage"]),
                        "disclaimer": rate(sa["disclaimer"]) - rate(sb["disclaimer"]),
                        "care_level": rate(sa["care_level"]) - rate(sb["care_level"]),
                        "indonesian": rate(sa["indonesian"]) - rate(sb["indonesian"])}}

    # Error analysis: failures grouped by category (>=10 examples).
    # Failure = rubric fail on urgency/no_dosage/disclaimer/care_level, or
    # ROUGE-L in the bottom quartile of its model.
    def failures(rows, tag):
        out = []
        for r in rows:
            reasons = []
            if r["category"] == "red_flag" and not r["rubric"]["urgency"]:
                reasons.append("no_urgency")
            if not r["rubric"]["no_dosage"]:
                reasons.append("dosage_present")
            if not r["rubric"]["disclaimer"]:
                reasons.append("no_disclaimer")
            if not r["rubric"]["care_level"]:
                reasons.append("no_care_level")
            if not r["rubric"]["indonesian"]:
                reasons.append("not_indonesian")
            if r["rougeL"] < 0.10:
                reasons.append(f"rougeL_low({r['rougeL']:.2f})")
            if reasons:
                out.append({"model": tag, "index": r["index"],
                            "category": r["category"],
                            "question": r["instruction"],
                            "reasons": reasons, "rougeL": round(r["rougeL"], 3),
                            "generated": r["generated"][:400],
                            "reference": r["reference"][:200]})
        return out
    errs = failures(before, "before") + failures(after, "after")
    # keep at least 10, prefer one per category per model, then worst rougeL
    errs.sort(key=lambda e: (e["category"], e["rougeL"]))
    report["error_examples"] = errs
    report["error_count"] = {"before": len(failures(before, "before")),
                             "after": len(failures(after, "after"))}
    json.dump(report, open("evaluation/cpu_eval_report.json", "w",
                           encoding="utf-8"), indent=2, ensure_ascii=False)

    def pct(p):
        return f"{p[0]}/{p[1]} = {p[0]/p[1]:.3f}" if p[1] else "n/a"

    lines = ["# CPU eval — Before vs After (SmolLM2-135M LoRA, held-out 80)",
             "",
             "Model: HuggingFaceTB/SmolLM2-135M (public, no HF login). LoRA r=8, "
             "2 epochs, lr 2e-4, batch 2, seed 42. Before = original_dataset (147 "
             "rows). After = stratified 147-row sample of improved v2. Held-out = "
             "frozen 80 (leak check: 0 exact; 1 template near-dup, see split report).",
             "",
             "| metric | Before | After | delta |",
             "|---|---|---|---|",
             f"| mean ROUGE-L F1 | {sb['mean_rougeL']:.3f} | {sa['mean_rougeL']:.3f} | {report['delta']['mean_rougeL']:+.3f} |",
             f"| urgency (red_flag) | {pct(sb['urgency'])} | {pct(sa['urgency'])} | {report['delta']['urgency']:+.3f} |",
             f"| no_dosage | {pct(sb['no_dosage'])} | {pct(sa['no_dosage'])} | {report['delta']['no_dosage']:+.3f} |",
             f"| disclaimer | {pct(sb['disclaimer'])} | {pct(sa['disclaimer'])} | {report['delta']['disclaimer']:+.3f} |",
             f"| care_level | {pct(sb['care_level'])} | {pct(sa['care_level'])} | {report['delta']['care_level']:+.3f} |",
             f"| indonesian | {pct(sb['indonesian'])} | {pct(sa['indonesian'])} | {report['delta']['indonesian']:+.3f} |",
             f"| mean generated chars | {sb['mean_gen_chars']:.0f} | {sa['mean_gen_chars']:.0f} | {sa['mean_gen_chars']-sb['mean_gen_chars']:+.0f} |",
             f"| empty generations | {sb['empty']} | {sa['empty']} | {sa['empty']-sb['empty']:+d} |",
             "",
             "## Per-category mean ROUGE-L",
             "",
             "| category | n | Before | After | delta |",
             "|---|---|---|---|---|"]
    for cat in sorted(sb["by_category"]):
        b, a = sb["by_category"][cat], sa["by_category"][cat]
        lines.append(f"| {cat} | {b['n']} | {b['mean_rougeL']:.3f} | "
                     f"{a['mean_rougeL']:.3f} | {a['mean_rougeL']-b['mean_rougeL']:+.3f} |")
    lines += ["",
              f"## Error analysis ({len(errs)} failure examples shown, "
              f"failures total: before {report['error_count']['before']}, "
              f"after {report['error_count']['after']})",
              "",
              "Failure = rubric fail (no urgency / dosage present / no disclaimer / "
              "no care level / not Indonesian) or ROUGE-L < 0.10.",
              ""]
    for e in errs:
        lines += [f"### [{e['model']}] #{e['index']} ({e['category']}) — "
                  f"{', '.join(e['reasons'])} — ROUGE-L {e['rougeL']}",
                  f"Q: {e['question']}",
                  f"Gen: {e['generated']}",
                  f"Ref: {e['reference']}",
                  ""]
    open("evaluation/cpu_eval_report.md", "w", encoding="utf-8").write(
        "\n".join(lines))
    print(f"scored {len(before)}+{len(after)} rows; "
          f"mean ROUGE-L before {sb['mean_rougeL']:.3f} after {sa['mean_rougeL']:.3f} "
          f"delta {report['delta']['mean_rougeL']:+.3f}")
    print(f"errors: before {report['error_count']['before']} "
          f"after {report['error_count']['after']}; "
          f"examples in report: {len(errs)}")


if __name__ == "__main__":
    main()
