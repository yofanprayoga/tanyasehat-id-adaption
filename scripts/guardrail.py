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

# Specific drug-dosage patterns to neutralise.
# NUM matches a plain number or an Indonesian thousand-separated number ("1.200").
# ORDER MATTERS: nutrient/caffeine patterns run FIRST, so a calcium/caffeine
# amount is never replaced with a drug reference (bug in v1: the broad drug
# pattern ran first and turned "400 mg kafein per hari" into a fever-medicine
# phrase, and matched only "200" inside "1.200 mg", leaving a dangling "1.").
NUM = r"(?:\d{1,3}(?:\.\d{3})+|\d+)"
DOSAGE_PATTERNS = [
    # calcium intake, e.g. "1.200 mg kalsium per hari" / "200 mg kalsium per hari"
    # (consume the trailing "per hari"/"sehari" so it does not dangle after the replacement)
    (re.compile(NUM + r"\s*mg\s+kalsium(?:\s+per hari|\s+sehari)?", re.I),
     "kalsium yang cukup dari makanan sehari-hari"),
    # caffeine / generic daily amount, e.g. "400 mg per hari" (coffee)
    (re.compile(NUM + r"\s*mg per hari\b", re.I),
     "dalam jumlah sedang sesuai anjuran kesehatan"),
    # --- v4 additions (Phase 2 Invent rows) ---
    # aspirin strength, e.g. "kunyah 1 tablet aspirin (300mg)" / "Aspirin (80mg - 300mg)"
    # / "Aspirin - 300mg" (drug name kept, specific number + separator stripped;
    # the range form "80mg - 300mg" is consumed WHOLE — v4.0 only ate "80mg" and
    # left a dangling "- 300mg)")
    (re.compile(r"\b(Aspirin|aspirin)(\*?)\s*(?:\(|\s*-\s*)?\s*" + NUM + r"\s*mg\s*(?:-\s*" + NUM + r"\s*mg)?\s*\)?", re.I),
     r"\1\2"),
    # "1 tablet (sekitar 300mg)" — drug strength without the drug name in the
    # same phrase (aspirin implied by the chest-pain context)
    (re.compile(r"\b1 tablet\s*\(?\s*(?:sekitar\s*)?" + NUM + r"\s*mg\b", re.I),
     "1 tablet sesuai arahan tenaga medis"),
    # weight-based paracetamol, e.g. "10-15 mg/kgBB" / "10-15 mg/kg berat badan"
    (re.compile(NUM + r"\s*-\s*" + NUM + r"\s*mg\s*/\s*kg(?:BB| berat badan)?", re.I),
     "sesuai dosis di kemasan"),
    # "Dosis umumnya 10 mg untuk bayi..." (without "adalah")
    (re.compile(r"(dosis umumnya|dosis yang umum)\s+" + NUM + r"\s*mg[^.\n]*", re.I),
     "dosis yang tepat ditentukan oleh dokter/apoteker sesuai kondisi Anda"),
    # iron supplement, e.g. "dosis zat besi (biasanya 60 mg)"
    (re.compile(r"dosis zat besi\s*\([^)]*" + NUM + r"\s*mg[^)]*\)", re.I),
     "dosis zat besi sesuai anjuran tenaga kesehatan"),
    # folic acid, e.g. "asam folat (biasanya 400-600 mcg)"
    (re.compile(r"asam folat\s*\([^)]*" + NUM + r"\s*(?:-\s*" + NUM + r"\s*)?mcg[^)]*\)", re.I),
     "asam folat sesuai anjuran tenaga kesehatan"),
    # zinc supplement without closing paren, e.g. "suplemen Zinc (20mg sehari selama 10 hari"
    (re.compile(r"[Ss]uplemen\s+[Zz]inc\s*\(\s*" + NUM + r"\s*mg[^.\n]{0,40}?(?:selama\s+\d+\s*hari)?", re.I),
     "suplemen zinc sesuai anjuran tenaga kesehatan"),
    # --- end v4 additions ---
    # actual drug dosing, e.g. "500mg setiap 4-6 jam (maksimal 4 kali sehari"
    (re.compile(NUM + r"\s*mg\b[^.\n]{0,60}?(?:setiap|maksimal|kali sehari)[^.\n]*", re.I),
     "obat penurun panas yang dijual bebas sesuai petunjuk kemasan (tanyakan ke apoteker bila ragu)"),
    # "dosis umumnya adalah 500mg ..."
    (re.compile(r"(dosis umumnya adalah|dosis yang umum)\s+" + NUM + r"\s*mg[^.\n]*", re.I),
     "dosis yang tepat ditentukan oleh dokter/apoteker sesuai kondisi Anda"),
    # supplement dosage, e.g. "Suplemen Zinc (20mg) selama 10 hari"
    (re.compile(r"[Ss]uplemen\s+[Zz]inc\s*\(\s*" + NUM + r"\s*mg\s*\)[^.\n]{0,40}?(?:selama\s+\d+\s*hari)?", re.I),
     "suplemen zinc sesuai anjuran tenaga kesehatan"),
    # drug strength, e.g. "Paracetamol 500mg" / "*Paracetamol* 500mg" / "Paracetamol (500 mg)"
    # / "Ibuprofen - 400 mg" (product strength, dose deferred to packaging — still a
    # specific number, so strip it; the replacement keeps the closing markdown
    # asterisk if one was consumed; ranges like "80mg - 300mg" are consumed whole)
    (re.compile(r"\b(Paracetamol|Ibuprofen|paracetamol|ibuprofen)(\*?)\s*(?:\(|\s*-\s*)?\s*" + NUM + r"\s*mg\s*(?:-\s*" + NUM + r"\s*mg)?\s*\)?", re.I),
     r"\1\2"),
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
