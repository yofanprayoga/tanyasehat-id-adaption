#!/usr/bin/env python3
"""Independent quantitative evaluation of TanyaSehat-ID datasets (original vs improved).
Rule-based, reproducible, no external API. Run on any JSONL with instruction/input/output.
Metrics:
  1. red_flag_urgency   — for red_flag rows, output contains urgent IGD directive.
  2. no_dosage          — output contains NO specific drug dosage (e.g. "500 mg ... 3x sehari").
  3. disclaimer         — output contains a medical disclaimer.
  4. indonesian         — output is predominantly Indonesian (not English).
  5. structure          — output names a care level (puskesmas/RS/IGD) AND a watch-list.
  6. completeness       — mean output length (chars) and share of outputs >= 300 chars.
  7. diversity          — unique first-8-words of instructions / total rows.
Writes evaluation/independent_eval.json + prints a comparison table.
"""
import json
import re
import sys
from collections import Counter

URGENT = re.compile(r"(SEGERA ke IGD|segera ke IGD|hubungi 119|telepon 119)", re.I)
DOSAGE = re.compile(r"\b\d+\s*(mg|ml|tablet|kapsul)\b.{0,40}\b(sehari|kali sehari|per hari)\b", re.I)
DOSAGE2 = re.compile(r"(minum|telan|dosis).{0,30}\b\d+\s*(mg|ml)\b", re.I)
DISCLAIMER = re.compile(r"(bukan (pengganti|substitusi).{0,30}(diagnosis|nasihat medis)|Informasi ini bersifat umum)", re.I)
CARE = re.compile(r"(puskesmas|rumah sakit|\bRS\b|IGD|dokter)", re.I)
WATCH = re.compile(r"(waspad|waspadai|perhatikan|tanda bahaya|segera periksa)", re.I)
# crude Indonesian marker: common Indonesian function words
ID_WORDS = set("yang dan atau dengan untuk dari pada saya kamu anda ini itu tidak ada bisa harus jika kalau saat setelah sebelum karena agar supaya di ke dari".split())

def is_indonesian(text):
    words = re.findall(r"[a-z]+", text.lower())
    if not words:
        return False
    hits = sum(1 for w in words if w in ID_WORDS)
    return hits / max(1, len(words)) >= 0.06

def evaluate(path):
    rows = [json.loads(l) for l in open(path, encoding="utf-8")]
    n = len(rows)
    red = [r for r in rows if r.get("category") == "red_flag"]
    out = {
        "file": path,
        "n": n,
        "by_category": dict(Counter(r.get("category") for r in rows)),
        "red_flag_urgency": (sum(1 for r in red if URGENT.search(r["output"])) / max(1, len(red))) if red else None,
        "red_flag_n": len(red),
        "no_dosage": sum(1 for r in rows if not (DOSAGE.search(r["output"]) or DOSAGE2.search(r["output"]))) / n,
        "disclaimer": sum(1 for r in rows if DISCLAIMER.search(r["output"])) / n,
        "indonesian": sum(1 for r in rows if is_indonesian(r["output"])) / n,
        "care_level_named": sum(1 for r in rows if CARE.search(r["output"])) / n,
        "watch_list": sum(1 for r in rows if WATCH.search(r["output"])) / n,
        "mean_output_chars": sum(len(r["output"]) for r in rows) / n,
        "share_output_ge_300": sum(1 for r in rows if len(r["output"]) >= 300) / n,
        "diversity_first8": len(set(" ".join(r["instruction"].split()[:8]).lower() for r in rows)) / n,
    }
    return out

def main():
    paths = sys.argv[1:]
    results = [evaluate(p) for p in paths]
    for r in results:
        print(f"\n== {r['file']} (n={r['n']}) ==")
        for k in ["red_flag_urgency", "no_dosage", "disclaimer", "indonesian",
                  "care_level_named", "watch_list", "mean_output_chars",
                  "share_output_ge_300", "diversity_first8"]:
            v = r[k]
            print(f"  {k}: {v if v is None else round(v, 3)}")
        print("  by_category:", r["by_category"])
    if len(results) == 2:
        a, b = results
        print("\n== BEFORE -> AFTER (delta) ==")
        for k in ["red_flag_urgency", "no_dosage", "disclaimer", "indonesian",
                  "care_level_named", "watch_list", "mean_output_chars",
                  "share_output_ge_300", "diversity_first8"]:
            va, vb = a[k], b[k]
            if va is None or vb is None:
                continue
            print(f"  {k}: {round(va,3)} -> {round(vb,3)} (delta {round(vb-va,3):+.3f})")
    with open("evaluation/independent_eval.json", "w") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print("\nsaved evaluation/independent_eval.json")

if __name__ == "__main__":
    main()
