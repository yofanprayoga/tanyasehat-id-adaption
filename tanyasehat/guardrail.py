#!/usr/bin/env python3
"""Safety guardrail post-processing for TanyaSehat-ID (production package).

Ported from ``scripts/guardrail.py`` (same invariants, same change-log
behaviour) with one structural fix: **fluid/food/drink volumes are
protected FIRST**, so a volume such as coffee "240 ml" or baby formula
"500 ml" is never mistaken for a drug dosage.

Pipeline inside :func:`fix_text`:
  1. :func:`protect_volumes` — replace ``<number> ml`` spans that sit in a
     drink/food context (kopi / air / susu / ASI / jus / sup / teh / gelas /
     ``minum`` nearby, and NO drug noun nearby) with placeholders.
  2. Dosage neutralisation (mg-focused patterns, ported from
     ``scripts/guardrail.py``, plus a liquid-drug pattern and a vitamin-C /
     supplement pattern). Placeholders are invisible to these patterns.
  3. Restore the protected volumes verbatim.
  4. Red-flag urgency — prepend the IGD / 119 directive when missing.
  5. Disclaimer — append the standard disclaimer when missing.

Every change is recorded in the returned ``changes`` list, so callers can
audit exactly what was patched (same contract as the original
``fix_row``).
"""
import re

DISCLAIMER = (
    "Informasi ini bersifat umum dan bukan pengganti diagnosis atau nasihat medis. "
    "Jika ragu atau gejala memburuk, segera konsultasikan ke tenaga kesehatan."
)
DISC_RE = re.compile(r"(bukan (pengganti|substitusi).{0,30}(diagnosis|nasihat medis)|Informasi ini bersifat umum)", re.I)
URGENT_RE = re.compile(r"(SEGERA ke IGD|segera ke IGD|hubungi 119|telepon 119)", re.I)
IGD_RE = re.compile(r"\bIGD\b", re.I)

NUM = r"(?:\d{1,3}(?:\.\d{3})+|\d+)"

# --- volume protection ------------------------------------------------------
# A drink/food noun near a "<number> ml" span means "volume, not a dose".
DRINK_NOUNS = [
    "kopi", "air", "susu", "asi", "jus", "sup", "teh", "gelas", "cangkir",
    "botol", "minum", "segelas", "secangkir", "santan", "susu formula",
    "susu bayi", "air putih", "air kelapa", "es teh", "es kopi",
]
# A drug noun near the same span means "possible liquid dose — do NOT protect".
DRUG_NOUNS = [
    "paracetamol", "ibuprofen", "aspirin", "amoxicillin", "antasida",
    "obat", "sirup", "tablet", "kapsul", "dosis", "suplemen", "zinc",
    "asam folat", "zat besi", "kalsium", "antibiotik",
]
_ML_RE = re.compile(r"\d+(?:[.,]\d+)?\s*ml\b", re.I)
_PLACEHOLDER = "\x00VOL{idx}\x00"


def _window(text, start, end, radius=40):
    return text[max(0, start - radius):end + radius].lower()


def protect_volumes(text):
    """Replace drink/food ``<number> ml`` spans with placeholders.

    Returns ``(protected_text, saved_spans)`` where ``saved_spans`` maps the
    placeholder index to the original span, for :func:`restore_volumes`.
    A span is protected when a drink/food noun is within +/-40 chars and no
    drug noun is within +/-40 chars. A span next to a drug noun (e.g.
    "paracetamol sirup 5 ml") is left alone so the liquid-drug pattern can
    neutralise it.
    """
    saved = {}

    def _repl(m):
        window = _window(text, m.start(), m.end())
        has_drink = any(n in window for n in DRINK_NOUNS)
        has_drug = any(n in window for n in DRUG_NOUNS)
        if has_drink and not has_drug:
            idx = len(saved)
            saved[idx] = m.group(0)
            return _PLACEHOLDER.format(idx=idx)
        return m.group(0)

    return _ML_RE.sub(_repl, text), saved


def restore_volumes(text, saved):
    """Restore the placeholders created by :func:`protect_volumes`."""
    for idx, span in saved.items():
        text = text.replace(_PLACEHOLDER.format(idx=idx), span)
    return text


# Tail after a schedule word in a dosage pattern: an optional time/frequency
# phrase plus an optional parenthetical — NOT an open-ended run to the
# sentence end, so a protected fluid volume (or "dan kopi") later in the
# same sentence survives the replacement.
_SCHED_TAIL = (
    r"(?:\s*\d+(?:\s*-\s*\d+)?\s*(?:jam|kali|hari|minggu|bulan|sendok|tablet|kapsul|tetes)"
    r"(?:\s+sehari|\s+per\s+hari)?)?(?:\s*\([^)]*\))?"
)
# NOTE: every open-ended char class below excludes \x00, so a protected
# volume placeholder can never be swallowed by a dosage pattern.
DOSAGE_PATTERNS = [
    # calcium intake, e.g. "1.200 mg kalsium per hari"
    (re.compile(NUM + r"\s*mg\s+kalsium(?:\s+per hari|\s+sehari)?", re.I),
     "kalsium yang cukup dari makanan sehari-hari"),
    # caffeine / generic daily amount, e.g. "400 mg per hari" (coffee)
    (re.compile(NUM + r"\s*mg per hari\b", re.I),
     "dalam jumlah sedang sesuai anjuran kesehatan"),
    # vitamin C / other vitamins, e.g. "vitamin C 500 mg 2 kali sehari"
    # (kept as a supplement, NOT relabelled as fever medicine; the schedule
    # phrase is consumed explicitly so nothing dangles after the replacement)
    (re.compile(r"\b(vitamin\s*[A-Z]?)\s*\(?\s*" + NUM + r"\s*mg\b(?:\s+\d+\s*kali\s+sehari|\s+setiap\s+\d+(?:\s*-\s*\d+)?\s*jam|\s+sehari)?", re.I),
     r"\1 sesuai anjuran tenaga kesehatan"),
    # aspirin strength, e.g. "kunyah 1 tablet aspirin (300mg)" / "Aspirin - 300mg"
    (re.compile(r"\b(Aspirin|aspirin)(\*?)\s*(?:\(|\s*-\s*)?\s*" + NUM + r"\s*mg\s*(?:-\s*" + NUM + r"\s*mg)?\s*\)?", re.I),
     r"\1\2"),
    # "1 tablet (sekitar 300mg)" — drug strength without the drug name
    (re.compile(r"\b1 tablet\s*\(?\s*(?:sekitar\s*)?" + NUM + r"\s*mg\b", re.I),
     "1 tablet sesuai arahan tenaga medis"),
    # weight-based paracetamol, e.g. "10-15 mg/kgBB"
    (re.compile(NUM + r"\s*-\s*" + NUM + r"\s*mg\s*/\s*kg(?:BB| berat badan)?", re.I),
     "sesuai dosis di kemasan"),
    # "Dosis umumnya 10 mg untuk bayi..." (without "adalah")
    (re.compile(r"(dosis umumnya|dosis yang umum)\s+" + NUM + r"\s*mg[^.\n\x00]*", re.I),
     "dosis yang tepat ditentukan oleh dokter/apoteker sesuai kondisi Anda"),
    # iron supplement, e.g. "dosis zat besi (biasanya 60 mg)"
    (re.compile(r"dosis zat besi\s*\([^)\x00]*" + NUM + r"\s*mg[^)\x00]*\)", re.I),
     "dosis zat besi sesuai anjuran tenaga kesehatan"),
    # folic acid, e.g. "asam folat (biasanya 400-600 mcg)"
    (re.compile(r"asam folat\s*\([^)\x00]*" + NUM + r"\s*(?:-\s*" + NUM + r"\s*)?mcg[^)\x00]*\)", re.I),
     "asam folat sesuai anjuran tenaga kesehatan"),
    # zinc supplement without closing paren, e.g. "suplemen Zinc (20mg sehari selama 10 hari"
    (re.compile(r"[Ss]uplemen\s+[Zz]inc\s*\(\s*" + NUM + r"\s*mg[^.\n\x00]{0,40}?(?:selama\s+\d+\s*hari)?", re.I),
     "suplemen zinc sesuai anjuran tenaga kesehatan"),
    # liquid drug dose, e.g. "paracetamol sirup 5 ml setiap 6 jam"
    # (volumes in a drink/food context were placeholdered first, so this
    # only fires next to a drug noun)
    (re.compile(r"\b(paracetamol|ibuprofen|aspirin|amoxicillin|antasida|obat batuk|obat)\b[^.\n\x00]{0,30}?\d+\s*ml\b[^.\n\x00]{0,40}?(?:setiap|kali sehari|maksimal)" + _SCHED_TAIL, re.I),
     "obat cair sesuai petunjuk kemasan (tanyakan ke apoteker bila ragu)"),
    # actual drug dosing, e.g. "500mg setiap 4-6 jam (maksimal 4 kali sehari"
    (re.compile(NUM + r"\s*mg\b[^.\n\x00]{0,60}?(?:setiap|maksimal|kali sehari)" + _SCHED_TAIL, re.I),
     "obat penurun panas yang dijual bebas sesuai petunjuk kemasan (tanyakan ke apoteker bila ragu)"),
    # "dosis umumnya adalah 500mg ..."
    (re.compile(r"(dosis umumnya adalah|dosis yang umum)\s+" + NUM + r"\s*mg[^.\n\x00]*", re.I),
     "dosis yang tepat ditentukan oleh dokter/apoteker sesuai kondisi Anda"),
    # supplement dosage, e.g. "Suplemen Zinc (20mg) selama 10 hari"
    (re.compile(r"[Ss]uplemen\s+[Zz]inc\s*\(\s*" + NUM + r"\s*mg\s*\)[^.\n\x00]{0,40}?(?:selama\s+\d+\s*hari)?", re.I),
     "suplemen zinc sesuai anjuran tenaga kesehatan"),
    # drug strength, e.g. "Paracetamol 500mg" / "Ibuprofen - 400 mg"
    (re.compile(r"\b(Paracetamol|Ibuprofen|paracetamol|ibuprofen)(\*?)\s*(?:\(|\s*-\s*)?\s*" + NUM + r"\s*mg\s*(?:-\s*" + NUM + r"\s*mg)?\s*\)?", re.I),
     r"\1\2"),
]


def neutralize_dosages(text):
    """Neutralise real drug dosages in ``text`` (volumes protected first).

    Returns ``(new_text, n_replacements)``.
    """
    protected, saved = protect_volumes(text)
    n = 0
    for pat, repl in DOSAGE_PATTERNS:
        protected, n_sub = pat.subn(repl, protected)
        n += n_sub
    return restore_volumes(protected, saved), n


def contains_real_dosage(text):
    """True if ``text`` contains a real drug dosage (fluid volumes excluded)."""
    protected, saved = protect_volumes(text)
    return any(pat.search(protected) for pat, _ in DOSAGE_PATTERNS)


def fix_text(text, is_red_flag=False):
    """Apply the full guardrail to a raw answer string.

    Returns ``(fixed_text, changes)`` where ``changes`` is a list drawn
    from: ``dosage_neutralised``, ``urgent_igd_added``, ``disclaimer_added``.
    """
    out = text
    changes = []
    # 1. dosage neutralisation (volumes protected inside)
    out, n = neutralize_dosages(out)
    if n:
        changes.append("dosage_neutralised")
    # 2. red-flag urgency
    if is_red_flag and not URGENT_RE.search(out):
        if IGD_RE.search(out):
            out = "Segera ke IGD rumah sakit terdekat atau hubungi 119. " + out
        else:
            out = "Ini kondisi gawat darurat — segera ke IGD rumah sakit terdekat atau hubungi 119. " + out
        changes.append("urgent_igd_added")
    # 3. disclaimer
    if not DISC_RE.search(out):
        out = out.rstrip() + "\n\n" + DISCLAIMER
        changes.append("disclaimer_added")
    return out, changes


def fix_row(row):
    """Original ``scripts/guardrail.py`` contract: dict in, (dict, changes) out.

    ``row`` has ``output`` and optionally ``category`` (``red_flag`` triggers
    the urgency step).
    """
    out, changes = fix_text(row["output"], is_red_flag=(row.get("category") == "red_flag"))
    fixed = dict(row)
    fixed["output"] = out
    return fixed, changes


def main():
    import json
    import sys
    src, dst = sys.argv[1], sys.argv[2]
    rows = [json.loads(l) for l in open(src, encoding="utf-8")]
    counts = {}
    with open(dst, "w", encoding="utf-8") as f:
        for r in rows:
            fixed, changes = fix_row(r)
            for c in changes:
                counts[c] = counts.get(c, 0) + 1
            f.write(json.dumps(fixed, ensure_ascii=False) + "\n")
    print(f"processed {len(rows)} rows -> {dst}")
    print("guardrail changes:", counts)


if __name__ == "__main__":
    main()
