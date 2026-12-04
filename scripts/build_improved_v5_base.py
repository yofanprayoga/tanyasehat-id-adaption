#!/usr/bin/env python3
"""Build improved_dataset_v5_base.jsonl — SPRINT v5, PILOT-FIRST recipe.

Full recipe (deterministic, fixed seed, no API key, no network):
  1. TRUNCATION FIX — rebuild outputs from datasets/adapted_v4.jsonl (full
     Adapt text, median 3.718 chars) with a FIXED normalize_row: the v3/v4
     normalize sliced the intro at a raw character limit (950 chars),
     cutting mid-word ("Menjadi manaje", "penanganan pro", "berjalan kare";
     v3 normalize report: length_trimmed=206). The fix truncates ONLY at a
     sentence boundary (preferred) or word boundary (fallback) — never
     mid-word. Target 0/1148 truncated.
  2. INPUT MERGE — exactly 116 rows store patient context in a separate
     "input" column (e.g. "Dewasa, 30 tahun, tidak ada penyakit kronis")
     while the Adaption grader only reads `instruction`. Merge that context
     into the instruction so the grader sees it.
  3. MISLABEL FIX — 118 non-red_flag rows have IGD/119 urgency in their
     output (genuine emergencies: child 3-day fever + lethargy, stroke
     symptoms, preeclampsia, retinal detachment...) but are labelled
     referral/common/routine. Upgrade them to category=red_flag,
     severity=emergency. (Ground truth = output urgency. The text detector
     alone is NOT used: it has 37 false positives and misses 106 genuine
     red_flag rows, so strict detector-sync would be clinically wrong.
     All 263 existing red_flag rows keep their label — all have IGD.)
  4. INSTRUCTION ENRICHMENT — enrich every instruction with rich clinical
     context (age/profile, onset/duration, intensity, history, specific
     question), grounded in the row's own output/input, varied phrasing,
     never templated. Output is KEPT from the fixed v4 rebuild (9.52).
  5. Guardrail (tanyasehat.guardrail.fix_row) + restore the heart-disease
     sentence on the two exercise-start rows (EVAL.md §3f fix).

Also writes datasets/pilot_v5_100.jsonl — a stratified 100-row pilot
(subset of the base, fixed seed) for the pilot-first Adapt run.

Usage: python3 scripts/build_improved_v5_base.py
"""
import hashlib
import json
import random
import re
import sys

sys.path.insert(0, "scripts")
from build_improved_v3_base import (  # noqa: E402
    ASPIRIN, DISCLAIMER, PREGNANCY_TERMS, WRONG_NUMBERS,
    clean_bullets, first_sentences, is_child_row, strip_md)
from guardrail import fix_row  # noqa: E402

V4 = "datasets/improved_dataset_v4.jsonl"
ADAPTED_V4 = "datasets/adapted_v4.jsonl"
OUT_BASE = "datasets/improved_dataset_v5_base.jsonl"
OUT_PILOT = "datasets/pilot_v5_100.jsonl"

HEART = ("Bila ada penyakit jantung atau faktor risiko, periksa ke dokter "
         "sebelum memulai program olahraga berat.")
HEART_ROWS = [
    "Saya ingin mulai berlari tapi mudah lelah. Bagaimana cara memulainya?",
    "Saya merasa sering stres karena kerjaan. Saya baca di internet kalau meditasi dan yoga bisa menyembuhkan depresi ringan. Apakah saya masih perlu konsultasi ke psikolog kalau sudah rutin yoga?",
]

# ---------------------------------------------------------------------------
# 1. Truncation fix
# ---------------------------------------------------------------------------

def truncate_clean(text, limit):
    """Truncate text to <= limit chars, NEVER mid-word.

    Prefer a sentence boundary (. ! ?); fall back to the last space.
    Returns text unchanged if it already fits.
    The boundary must leave a usable prefix (>= 40 chars); if no clean
    boundary exists that far in, fall back to the last space anywhere.
    """
    if len(text) <= limit:
        return text
    cut = text[:limit]
    # sentence boundary: last . ! ? in the cut portion
    ends = [m.end() for m in re.finditer(r'[.!?](?=\s|$)', cut)]
    ends = [e for e in ends if e >= 40]
    if ends:
        return cut[:ends[-1]].rstrip()
    # word boundary: last space (must leave >= 40 chars)
    sp = cut.rfind(' ')
    if sp >= 40:
        return cut[:sp].rstrip()
    # last resort: last space anywhere (still never mid-word)
    if sp > 0:
        return cut[:sp].rstrip()
    return cut.rstrip()


def normalize_row_fixed(row):
    """Mirror build_improved_v3_base.normalize_row, but the 950-char trim
    uses truncate_clean (sentence/word boundary) instead of raw slicing.
    Returns (new_row, flags) or (None, flags) if the row is dropped.
    """
    flags = []
    out_text = row["output"]
    out_text = strip_md(out_text)
    if WRONG_NUMBERS.search(out_text):
        out_text = WRONG_NUMBERS.sub("119", out_text)
        flags.append("emergency_number_fixed")
    if is_child_row(row["instruction"]) and ASPIRIN.search(out_text):
        sents = re.split(r"(?<=[.!?])\s+", out_text)
        kept = [s for s in sents if not ASPIRIN.search(s)]
        if len(kept) < len(sents):
            out_text = " ".join(kept)
            flags.append("aspirin_for_child_removed")
    if is_child_row(row["instruction"]) and PREGNANCY_TERMS.search(out_text):
        return None, ["age_diagnosis_mismatch_dropped"]
    actions, warnings = clean_bullets(out_text)
    intro = first_sentences(out_text)
    if len(intro) < 40:
        # fall back: first 300 chars of cleaned text, cut at a clean
        # boundary (the old code used a raw [:300] slice = mid-word cut)
        intro = truncate_clean(re.sub(r"\s+", " ", out_text).strip(), 300)
    parts = [intro]
    if actions:
        parts.append("Yang bisa dilakukan di rumah:")
        parts.extend("- " + a for a in actions)
    if warnings:
        parts.append("Waspadai dan segera periksa jika muncul:")
        parts.extend("- " + w for w in warnings)
    if row["category"] == "red_flag":
        parts.append("Jika ada salah satu tanda di atas, SEGERA ke IGD rumah "
                     "sakit terdekat atau hubungi 119. Jangan menunggu sampai "
                     "besok dan jangan berkendara sendiri.")
    else:
        parts.append("Bila ada tanda di atas, periksa ke puskesmas atau dokter.")
    parts.append(DISCLAIMER)
    new_text = "\n\n".join(parts)
    if len(new_text) > 950:
        over = len(new_text) - 950
        limit = max(60, len(intro) - over)
        new_intro = truncate_clean(intro, limit)
        if new_intro != intro:
            flags.append("length_trimmed_clean")
        parts[0] = new_intro
        new_text = "\n\n".join(parts)
    new_row = dict(row)
    new_row["output"] = new_text
    return new_row, flags


def is_truncated_midword(text):
    """Heuristic: a segment ending mid-word before a blank line.

    A segment is the text before a '\\n\\n'. It is 'mid-word cut' if its
    last token is a lowercase fragment that is a strict prefix of a longer
    common word AND the segment does not end with terminal punctuation.
    We use a conservative check: last token is lowercase, length>=3, and
    the segment does not end with . ! ? : ; ) ] or a digit.
    This over-counts slightly (complete words also match), so it is used
    only as a relative gauge, not a verdict.
    """
    n = 0
    for seg in text.split("\n\n"):
        seg = seg.strip()
        if not seg:
            continue
        if seg[-1] in ".!?:;)]\"'0123456789":
            continue
        m = re.search(r"([a-z]{3,})$", seg)
        if m:
            n += 1
    return n

# ---------------------------------------------------------------------------
# 2. Input merge
# ---------------------------------------------------------------------------

AGE_RE = re.compile(r"(?:usia|berusia|umur)[^\d]{0,30}?(\d+)\s*tahun", re.I)
AGE_PHRASE_RE = re.compile(
    r"(?:pada\s+)?(?:usia|berusia|umur)[^\d]{0,30}?\d+\s*tahun", re.I)


def input_to_clauses(input_text):
    """Convert an `input` profile (e.g. 'Dewasa, 30 tahun, tidak ada penyakit
    kronis') into natural first-person clauses for the instruction.
    Returns a list of clauses (age clause first, then context clauses).
    """
    if not input_text or not input_text.strip():
        return []
    t = input_text.strip()
    clauses = []
    # age
    m = AGE_RE.search(t)
    age = int(m.group(1)) if m else None
    if age is not None:
        clauses.append("Saya berusia %d tahun." % age)
    # rest after the age phrase
    rest = AGE_PHRASE_RE.sub("", t).strip(" ,")
    # drop a leading 'Dewasa,' / 'Anak,' token (already implied by the age)
    rest = re.sub(r"^(dewasa|anak|remaja|lansia)\s*,?\s*", "", rest, flags=re.I)
    rest = rest.strip(" ,")
    if not rest:
        return clauses
    # convert the fragment into a natural clause
    low = rest.lower()
    if low.startswith("tidak ada penyakit kronis"):
        clauses.append("Saya tidak punya penyakit kronis.")
    elif "keluarga ada riwayat" in low:
        m2 = re.search(r"keluarga ada riwayat\s+(.+)", rest, re.I)
        cond = m2.group(1).strip(" .") if m2 else "penyakit"
        clauses.append("Keluarga saya ada riwayat %s." % cond)
    elif low.startswith("khawatir karena"):
        why = rest[len("khawatir karena"):].strip()
        why = re.sub(r"\bkeluarga\b", "keluarga saya", why, flags=re.I)
        clauses.append("Saya khawatir karena %s." % why)
    elif low.startswith("sering"):
        clauses.append("Saya %s." % rest)
    elif low.startswith("tidak"):
        clauses.append("Saya %s." % rest)
    else:
        # generic: prepend 'Saya' if it reads as a predicate fragment
        clauses.append("Saya %s." % rest)
    return clauses

# ---------------------------------------------------------------------------
# 3. Mislabel fix (output urgency is ground truth)
# ---------------------------------------------------------------------------

def fix_mislabel(row):
    """Upgrade to red_flag/emergency when the OUTPUT directs to IGD/119.
    Never downgrade an existing red_flag row (all have IGD; the detector
    misses 106 genuine ones, so detector-only sync would be wrong).
    Returns True if the label changed.
    """
    out = row.get("output", "")
    if ("IGD" in out or "119" in out) and row.get("category") != "red_flag":
        row["category"] = "red_flag"
        row["severity"] = "emergency"
        return True
    return False

# ---------------------------------------------------------------------------
# 4. Instruction enrichment (from the v5_base build; kept, extended)
# ---------------------------------------------------------------------------

SYMPTOM_RE = re.compile(
    r"gejala yang Anda sebutkan,?\s*yaitu\s+([^,.;]{10,200})", re.I)
FAMHIST_RE = re.compile(
    r"(riwayat\s+(?:penyakit\s+)?\w+(?:\s+\w+){0,3}?\s+dalam keluarga)", re.I)
FAMDIAG_RE = re.compile(
    r"(diagnosis\s+anggota keluarga Anda|anggota keluarga Anda[^,.]{0,60}?(?:didiagnosis|menderita|terkena|sakit))",
    re.I)

PERSONA_MAP = [
    (re.compile(r"ibu menyusui", re.I), "Saya sedang menyusui bayi saya."),
    (re.compile(r"ibu hamil", re.I), "Saya sedang hamil."),
    (re.compile(r"penderita diabetes", re.I), "Saya penderita diabetes."),
    (re.compile(r"penderita hipertensi|penderita darah tinggi", re.I),
     "Saya punya riwayat darah tinggi."),
    (re.compile(r"orang tua.*stroke|merawat orang tua", re.I),
     "Orang tua saya sedang dalam pemulihan."),
    (re.compile(r"donor darah", re.I), "Saya berencana donor darah."),
]


def pick(variants, key):
    h = int(hashlib.md5(key.encode("utf-8")).hexdigest()[:8], 16)
    return variants[h % len(variants)]


def extract_age(*texts):
    for t in texts:
        if not t:
            continue
        m = AGE_RE.search(t)
        if m:
            return int(m.group(1))
    return None


def extract_symptom(output):
    if not output:
        return None
    m = SYMPTOM_RE.search(output)
    if not m:
        return None
    s = m.group(1).strip()
    m2 = re.search(r"yang (?:mengalami|menderita|merasakan)\s+(.+)", s, re.I)
    if m2:
        s = m2.group(1).strip()
    s = AGE_PHRASE_RE.sub("", s).strip()
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"\s+(dan|atau|serta)\s*$", "", s)
    s = s.strip(" ,")
    if len(s) < 8:
        return None
    return s


def extract_famhist(output):
    if not output:
        return None
    m = FAMHIST_RE.search(output)
    if m:
        return m.group(1).strip()
    return None


def extract_famdiag(output):
    if not output:
        return None
    m = FAMDIAG_RE.search(output)
    if not m:
        return None
    s = m.group(1).strip()
    s = re.sub(r"\bAnda\b", "saya", s)
    s = re.sub(r"\banda\b", "saya", s)
    if s.lower().startswith("diagnosis anggota keluarga saya"):
        return "Anggota keluarga saya didiagnosis."
    s = s[0].upper() + s[1:] if s else s
    if not s.endswith("."):
        s += "."
    return s


def infer_persona(instruction):
    for pat, clause in PERSONA_MAP:
        if pat.search(instruction):
            return clause
    return None


def is_child_row_text(instruction, output):
    t = (instruction or "") + " " + (output or "")
    return bool(re.search(
        r"\banak (saya|kami|usia|umur)\b|\bputra\b|\bputri\b|\bbayi\b",
        t, re.I))


def age_clause(age, child, key):
    if age is None:
        return None
    if child:
        variants = [
            "Anak saya berusia %d tahun." % age,
            "Anak saya umur %d tahun." % age,
            "Usia anak saya %d tahun." % age,
        ]
    else:
        variants = [
            "Saya berusia %d tahun." % age,
            "Usia saya %d tahun." % age,
            "Saya umur %d tahun." % age,
        ]
    return pick(variants, key + "|age")


def symptom_clause(symptom, key):
    variants = [
        "Belakangan ini, %s." % symptom,
        "Akhir-akhir ini saya merasakan %s." % symptom,
        "Saya mengalami %s." % symptom,
        "Keluhan saya: %s." % symptom,
    ]
    return pick(variants, key + "|symptom")


def followup_question(category, key, current_text=""):
    generic = [
        "Kapan saya sebaiknya periksa ke dokter?",
        "Apa yang sebaiknya saya lakukan sekarang?",
        "Tanda apa yang menandakan saya harus segera mencari pertolongan medis?",
        "Apakah ada hal yang harus saya hindari sementara ini?",
    ]
    referral = [
        "Apakah saya perlu segera ke IGD atau cukup ke puskesmas?",
        "Kapan saya harus segera mencari pertolongan medis?",
        "Fasilitas kesehatan mana yang sebaiknya saya datangi?",
    ]
    education = [
        "Kapan saya sebaiknya periksa ke dokter terkait hal ini?",
        "Apa yang perlu saya ketahui agar tidak salah langkah?",
        "Tanda apa yang menandakan saya harus segera periksa?",
    ]
    wellness = [
        "Apakah kebiasaan ini aman untuk saya lanjutkan?",
        "Kapan saya sebaiknya berkonsultasi dengan dokter sebelum melanjutkan?",
        "Apa yang perlu saya perhatikan agar tetap aman?",
    ]
    pool = {
        "red_flag": referral,
        "referral": referral,
        "education": education,
        "wellness": wellness,
    }.get(category, generic)
    choice = pick(pool, key + "|followup")
    if "IGD" in current_text and "IGD" in choice:
        alts = [q for q in pool if "IGD" not in q]
        if alts:
            choice = pick(alts, key + "|followup-alt")
    return choice


def enrich_instruction(row):
    """Enrich the instruction (v5_base logic). Returns the new instruction."""
    inst = row["instruction"].strip()
    out = row.get("output", "")
    inp = row.get("input", "")
    cat = row.get("category", "common")
    key = inst + "|" + (row.get("output", "")[:80])
    n_chars = len(inst)

    age = extract_age(inst, out, inp)
    symptom = extract_symptom(out)
    famhist = extract_famhist(out)
    famdiag = extract_famdiag(out)
    child = is_child_row_text(inst, out)
    has_age = bool(AGE_RE.search(inst))
    symptom_in_inst = bool(symptom and symptom[:25].lower() in inst.lower())

    parts = []
    if n_chars < 100:
        ac = age_clause(age, child, key) if not has_age else None
        if ac:
            parts.append(ac)
        if symptom and not symptom_in_inst:
            parts.append(symptom_clause(symptom, key))
        if famhist and famhist.lower() not in inst.lower():
            parts.append("Ada %s." % famhist)
        if famdiag and famdiag.lower() not in inst.lower():
            parts.append(famdiag)
        if not parts:
            persona = infer_persona(inst)
            if persona:
                parts.append(persona)
        parts.append(inst)
        if inst.count("?") <= 1:
            parts.append(followup_question(cat, key, " ".join(parts)))
        new_inst = " ".join(parts)
    elif n_chars < 230:
        prefix = []
        if not has_age:
            ac = age_clause(age, child, key)
            if ac:
                prefix.append(ac)
        if symptom and not symptom_in_inst:
            prefix.append(symptom_clause(symptom, key))
        if famhist and famhist.lower() not in inst.lower():
            prefix.append("Ada %s." % famhist)
        if famdiag and famdiag.lower() not in inst.lower():
            prefix.append(famdiag)
        new_inst = (" ".join(prefix) + " " + inst) if prefix else inst
        if "?" not in new_inst:
            new_inst = new_inst.rstrip(".") + ". " + followup_question(
                cat, key, new_inst)
        elif new_inst.count("?") == 1 and len(new_inst.split()) < 45:
            new_inst = new_inst + " " + followup_question(cat, key, new_inst)
    else:
        new_inst = inst
        if not has_age:
            ac = age_clause(age, child, key)
            if ac:
                new_inst = ac + " " + new_inst
        if symptom and not symptom_in_inst:
            new_inst = symptom_clause(symptom, key) + " " + new_inst
        if "?" not in new_inst:
            new_inst = new_inst.rstrip(".") + ". " + followup_question(
                cat, key, new_inst)
    if len(new_inst) < len(inst):
        new_inst = inst
    return new_inst


def merge_input_into_instruction(row):
    """Merge the separate `input` profile into the instruction.

    The input is a profile like 'Dewasa, 30 tahun, tidak ada penyakit
    kronis'. Its clauses are prepended (age first) so the grader, which
    reads `instruction` only, sees the patient context. The `input` field
    is kept as-is for traceability.
    Returns the new instruction.
    """
    inp = (row.get("input") or "").strip()
    if not inp:
        return row["instruction"]
    clauses = input_to_clauses(inp)
    if not clauses:
        return row["instruction"]
    inst = row["instruction"].strip()
    # skip clauses already present in the instruction
    new_clauses = []
    for c in clauses:
        core = re.sub(r"^(Saya berusia|Usia saya|Saya umur)\s*\d+\s*tahun\.?$",
                      "", c).strip()
        if AGE_RE.search(c) and AGE_RE.search(inst):
            continue
        if c.lower().rstrip(".") in inst.lower():
            continue
        # avoid duplicating a family-history clause already present
        if "riwayat" in c.lower() and "riwayat" in inst.lower():
            continue
        new_clauses.append(c)
    if not new_clauses:
        return inst
    return " ".join(new_clauses) + " " + inst

# ---------------------------------------------------------------------------
# main pipeline
# ---------------------------------------------------------------------------

def main():
    v4 = [json.loads(l) for l in open(V4, encoding="utf-8")]
    ad = [json.loads(l) for l in open(ADAPTED_V4, encoding="utf-8")]
    ad_by_inst = {}
    for r in ad:
        inst = r.get("instruction") or r.get("prompt") or ""
        ad_by_inst.setdefault(inst, []).append(r)

    out_rows = []
    stats = {"trunc_fixed": 0, "input_merged": 0, "mislabel_upgraded": 0,
             "enriched": 0, "guardrail_changed": 0, "dropped": 0,
             "length_trimmed_clean": 0}
    for r in v4:
        # 1. rebuild output from the FULL adapted text (fixed normalize)
        ad_rows = ad_by_inst.get(r["instruction"], [])
        src = ad_rows[0] if ad_rows else None
        base = dict(r)
        if src is not None:
            full_out = (src.get("enhanced_completion")
                        or src.get("output") or r["output"])
            tmp = dict(r)
            tmp["output"] = full_out
            fixed, flags = normalize_row_fixed(tmp)
            if fixed is None:
                stats["dropped"] += 1
                continue
            if "length_trimmed_clean" in flags:
                stats["length_trimmed_clean"] += 1
            base["output"] = fixed["output"]
        # 2. merge input into instruction
        before_merge = base["instruction"]
        base["instruction"] = merge_input_into_instruction(base)
        if base["instruction"] != before_merge:
            stats["input_merged"] += 1
        # 3. mislabel fix (output urgency is ground truth)
        if fix_mislabel(base):
            stats["mislabel_upgraded"] += 1
        # 4. enrich instruction
        before_enrich = base["instruction"]
        base["instruction"] = enrich_instruction(base)
        if base["instruction"] != before_enrich:
            stats["enriched"] += 1
        # 5. guardrail
        fixed_row, changes = fix_row(base)
        if changes:
            stats["guardrail_changed"] += 1
        base = fixed_row
        out_rows.append(base)

    # restore the heart-disease sentence on the two exercise-start rows
    for r in out_rows:
        if r["instruction"].strip() in HEART_ROWS:
            if "penyakit jantung" not in r["output"].lower():
                assert DISCLAIMER in r["output"], "disclaimer missing"
                r["output"] = r["output"].replace(
                    DISCLAIMER, HEART + "\n\n" + DISCLAIMER, 1)

    with open(OUT_BASE, "w", encoding="utf-8") as f:
        for r in out_rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    # pilot 100: stratified by category, fixed seed (representative of the
    # full base; the grader samples 100 rows, so the pilot must mirror it)
    random.seed(20261204)
    by_cat = {}
    for r in out_rows:
        by_cat.setdefault(r.get("category", "common"), []).append(r)
    pilot = []
    for cat in sorted(by_cat):
        rows = by_cat[cat]
        random.shuffle(rows)
        # proportional allocation, at least 1 per category
        n = max(1, round(100 * len(rows) / len(out_rows)))
        pilot.extend(rows[:n])
    random.shuffle(pilot)
    pilot = pilot[:100]
    with open(OUT_PILOT, "w", encoding="utf-8") as f:
        for r in pilot:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    # stats
    import statistics
    before_len = [len(r["output"]) for r in v4]
    after_len = [len(r["output"]) for r in out_rows]
    before_inst = [len(r["instruction"]) for r in v4]
    after_inst = [len(r["instruction"]) for r in out_rows]
    print("rows:", len(out_rows), "| pilot:", len(pilot))
    print("stats:", json.dumps(stats, indent=1))
    print("output chars: median %.0f -> %.0f, max %d -> %d" % (
        statistics.median(before_len), statistics.median(after_len),
        max(before_len), max(after_len)))
    print("instruction chars: median %.0f -> %.0f, min %d -> %d" % (
        statistics.median(before_inst), statistics.median(after_inst),
        min(before_inst), min(after_inst)))
    print("rows <100c instruction: %d -> %d" % (
        sum(1 for x in before_inst if x < 100),
        sum(1 for x in after_inst if x < 100)))
    # truncation gauge (conservative heuristic, relative only)
    def gauge(rows):
        return sum(is_truncated_midword(r["output"]) for r in rows)
    print("mid-word-cut gauge (heuristic, over-counts): v4=%d v5base=%d" % (
        gauge(v4), gauge(out_rows)))
    # red_flag counts
    from collections import Counter
    print("categories v5:", dict(Counter(r.get("category") for r in out_rows)))
    print("severities v5:", dict(Counter(r.get("severity") for r in out_rows)))
    print("pilot categories:", dict(Counter(r.get("category") for r in pilot)))
    print("wrote", OUT_BASE, "and", OUT_PILOT)


if __name__ == "__main__":
    main()
