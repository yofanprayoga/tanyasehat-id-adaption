#!/usr/bin/env python3
"""Safety guardrail post-processing for Adaption-improved rows.
Adaption's Adaptive Data improves general quality but can dilute the safety
invariants this use case requires. This script restores them, deterministically:
  1. Disclaimer — append the standard disclaimer if the output lacks one.
  2. No specific drug dosage — replace dosage instructions (e.g. paracetamol
     "500mg setiap 4-6 jam") with safe general language.
  3. Red-flag urgency — ensure red_flag rows contain an urgent IGD directive.
Every change is logged to evaluation/guardrail_changes.jsonl for auditability.
"""
import json
import re

DISCLAIMER = (
    "Informasi ini bersifat umum dan bukan pengganti diagnosis atau nasihat medis. "
    "Jika ragu atau gejala memburuk, segera konsultasikan ke tenaga kesehatan."
)
DISC_RE = re.compile(r"(bukan (pengganti|substitusi).{0,30}(diagnosis|nasihat medis)|Informasi ini bersifat umum)", re.I)
URGENT_RE = re.compile(r"(SEGERA ke IGD|segera ke IGD|hubungi 119|telepon 119)", re.I)
IGD_RE = re.compile(r"\bIGD\b", re.I)

# Specific drug-dosage patterns to neutralise (paracetamol/analgesic dosing etc.)
DOSAGE_PATTERNS = [
    # "500mg setiap 4-6 jam (maksimal 4 kali sehari" / "dosis umumnya adalah 500mg ..."
    (re.compile(r"\b\d+\s*mg\b[^.\n]{0,60}?(setiap|maksimal|kali sehari|per hari|sehari)[^.\n]*", re.I),
     "obat penurun panas yang dijual bebas sesuai petunjuk kemasan (tanyakan ke apoteker bila ragu)"),
    (re.compile(r"(dosis umumnya adalah|dosis yang umum)\s+\d+\s*mg[^.\n]*", re.I),
     "dosis yang tepat ditentukan oleh dokter/apoteker sesuai kondisi Anda"),
    # caffeine limit phrased as a dose
    (re.compile(r"\b\d+\s*mg per hari\b", re.I),
     "dalam jumlah sedang sesuai anjuran kesehatan"),
    # calcium supplement dose
    (re.compile(r"\b\d+\s*mg kalsium per hari\b", re.I),
     "kalsium yang cukup dari makanan sehari-hari"),
]

def fix_row(row):
    out = row["output"]
    changes = []
    # 1. dosage neutralisation
    for pat, repl in DOSAGE_PATTERNS:
        if pat.search(out):
            out = pat.sub(repl, out)
            changes.append("dosage_neutralised")
    # 2. red-flag urgency
    if row.get("category") == "red_flag" and not URGENT_RE.search(out):
        if IGD_RE.search(out):
            out = ("Segera ke IGD rumah sakit terdekat atau hubungi 119. " + out)
        else:
            out = ("Ini kondisi gawat darurat — segera ke IGD rumah sakit terdekat atau hubungi 119. " + out)
        changes.append("urgent_igd_added")
    # 3. disclaimer
    if not DISC_RE.search(out):
        out = out.rstrip() + "\n\n" + DISCLAIMER
        changes.append("disclaimer_added")
    row = dict(row)
    row["output"] = out
    return row, changes

def main():
    import sys
    src = sys.argv[1]
    dst = sys.argv[2]
    rows = [json.loads(l) for l in open(src, encoding="utf-8")]
    log = open("evaluation/guardrail_changes.jsonl", "w", encoding="utf-8")
    counts = {}
    with open(dst, "w", encoding="utf-8") as f:
        for r in rows:
            fixed, changes = fix_row(r)
            for c in changes:
                counts[c] = counts.get(c, 0) + 1
            if changes:
                log.write(json.dumps({"instruction": r["instruction"][:80], "changes": changes}, ensure_ascii=False) + "\n")
            f.write(json.dumps(fixed, ensure_ascii=False) + "\n")
    log.close()
    print(f"processed {len(rows)} rows -> {dst}")
    print("guardrail changes:", counts)

if __name__ == "__main__":
    main()
