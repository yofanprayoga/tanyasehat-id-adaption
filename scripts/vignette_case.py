#!/usr/bin/env python3
"""Build pilot_v5_100_v2.jsonl — PILOT #2: formal clinical vignette format.

Hypothesis (pilot #1 disproved enrichment): the grader's message_quality
caps at 8 for conversational patient voice (max=8, median=7, avg 6.96 in
pilot #1 AND in v3/v4). The reference (numi_dataset_diagnosis) is a formal
diagnosis-case dataset (mean message 8.36). Pilot #2 tests whether a
FUNDAMENTALLY DIFFERENT format — a formal, structured clinical vignette —
breaks the ceiling.

Format: "Seorang pasien [usia] tahun datang dengan keluhan [gejala] sejak
[durasi]. [Gejala penyerta]. Riwayat: [riwayat]. Pertanyaan: [pertanyaan
spesifik]."

Conversion (deterministic). The vignette is built from STRUCTURED slots,
not by naive pronoun replacement (which breaks when the speaker is a
caregiver / health worker rather than the patient):
- Patient: who is sick (saya / anak / ibu / ayah / istri / suami /
  lansia / bayi / health-worker asking about someone else).
- Age: of the PATIENT (from instruction/output/input).
- Complaint + course: content sentences of the enriched instruction,
  with the subject dropped and the predicate kept (no "Saya"->"Pasien"
  swap that would mislabel a caregiver as the patient).
- History: from `input` when present.
- Question: the "?" sentence(s), kept verbatim, prefixed "Pertanyaan:".
- Output / category / severity / input are KEPT unchanged from pilot #1
  (same 100 rows, same sample — only the instruction format changes,
  so the comparison isolates the format effect).

Usage: python3 scripts/build_pilot_v5_v2.py
"""
import json
import re
import sys

sys.path.insert(0, "scripts")
from build_improved_v5_base import AGE_RE, extract_age  # noqa: E402

SRC = "datasets/pilot_v5_100.jsonl"
DST = "datasets/pilot_v5_100_v2.jsonl"

# Broader age patterns (the shared AGE_RE requires 'usia/umur' before the
# number, but rows also use 'Saya 36 tahun', 'Dewasa, 42 tahun',
# 'laki-laki usia 20 tahun', 'Anak saya 5 tahun').
AGE_PATTERNS = [
    re.compile(r"(?:usia|berusia|umur)[^\d]{0,30}?(\d+)\s*tahun", re.I),
    re.compile(r"\bSaya\s+(\d+)\s*tahun\b", re.I),
    re.compile(r"\b(?:Dewasa|Anak|Remaja|Lansia)\s*,?\s*(\d+)\s*tahun\b", re.I),
    re.compile(r"\b(?:laki-laki|perempuan)\s+usia\s+(\d+)\s*tahun\b", re.I),
    re.compile(r"\bAnak\s+(?:saya\s+)?(?:usia\s+|umur\s+)?(\d+)\s*tahun\b", re.I),
    re.compile(r"\bBayi\s+(?:usia\s+|umur\s+)?(\d+)\s*bulan\b", re.I),
]
AGE_CLAUSE_RE = re.compile(
    r"^(Saya|Pasien|Anak saya|Anak pasien)\s+"
    r"(?:(laki-laki|perempuan)\s+)?(?:(ber)?usia\s+|umur\s+)?\d+\s*tahun\.?\s*",
    re.I)
AGE_CLAUSE_RE2 = re.compile(
    r"^(Usia (saya|pasien)|Umur (saya|pasien))\s+\d+\s*tahun\.?\s*", re.I)
# speaker framing that is NOT clinical content (drop it; the patient is
# the person being asked about)
FRAMING_RE = re.compile(
    r"^(saya|pasien)\s+mau\s+(konsultasi|tanya|bertanya)\s+soal\s+", re.I)

INFORMAL_OPENERS = re.compile(
    r"^(halo|hai|selamat\s+(pagi|siang|sore|malam)|pak|bu|sus|dok|suster|"
    r"aduh|tolong|permisi|maaf)[,\s.]+", re.I)
# a titled addressee ('Bu Kader, ...', 'Pak Dokter, ...') — the role word
# survives the opener strip above, so drop the whole addressee
ADDRESSEE_RE = re.compile(
    r"^(bu|pak)\s+(kader|dokter|bidan|perawat|suster)\b[,\s.]*", re.I)
INFORMAL_WORDS = [
    (re.compile(r"\bbanget\b", re.I), "sangat"),
    (re.compile(r"\bnggak\b", re.I), "tidak"),
    (re.compile(r"\bngga\b", re.I), "tidak"),
    (re.compile(r"\bgak\b", re.I), "tidak"),
    (re.compile(r"\bkayak\b", re.I), "seperti"),
    (re.compile(r"\bgimana\b", re.I), "bagaimana"),
    (re.compile(r"\btuh\b", re.I), ""),
    (re.compile(r"\bsih\b", re.I), ""),
    (re.compile(r"\bdong\b", re.I), ""),
    (re.compile(r"\bkok\b", re.I), ""),
    (re.compile(r"\blho\b", re.I), ""),
]


def extract_age_broad(*texts):
    for t in texts:
        if not t:
            continue
        for pat in AGE_PATTERNS:
            m = pat.search(t)
            if m:
                return int(m.group(1))
    return None


def strip_age_from_text(t):
    """Remove age phrases from a text (so the age does not leak into the
    body/history). Returns the cleaned text."""
    for pat in AGE_PATTERNS:
        t = pat.sub("", t)
    t = re.sub(r"\s+", " ", t).strip(" ,")
    return t


def formalize(text):
    """Remove informal openers + colloquial vocabulary (keep the person)."""
    t = text
    for _ in range(3):
        # addressee ('Bu Kader,') FIRST — the opener strip would otherwise
        # eat 'Bu ' and leave the bare role word 'Kader,' behind
        t2 = ADDRESSEE_RE.sub("", t).strip()
        t2 = INFORMAL_OPENERS.sub("", t2).strip()
        if t2 == t:
            break
        t = t2
    for pat, rep in INFORMAL_WORDS:
        t = pat.sub(rep, t)
    return re.sub(r"\s+", " ", t).strip()


def identify_patient(row):
    """Return (descriptor, is_self) where descriptor is the formal patient
    noun phrase WITHOUT the age, e.g. 'Seorang pasien', 'Seorang anak',
    'Seorang perempuan', 'Seorang laki-laki', 'Seorang lansia', 'Seorang bayi'.
    is_self=True when the speaker IS the patient."""
    inst = row["instruction"]
    out = row.get("output", "")
    text = (inst + " " + out).lower()
    # health worker asking about someone else -> patient is the other person
    if re.search(r"\bsaya\s+(kader|perawat|bidan|dokter)\b", text):
        # fall through to the subject mentioned (child / warga / pasien)
        pass
    if re.search(r"\banak (saya|pasien|tersebut)\b", text) or \
            re.search(r"\banak (saya|kami)\b", inst.lower()):
        return "Seorang anak", False
    if re.search(r"\bbayi\b", text):
        return "Seorang bayi", False
    if re.search(r"\bibu saya\b", text) or re.search(r"\bibunya\b", text):
        return "Seorang perempuan", False
    if re.search(r"\bayah saya\b|\bbapak\b", text):
        return "Seorang laki-laki", False
    if re.search(r"\bistri saya\b", text):
        return "Seorang perempuan", False
    if re.search(r"\bsuami saya\b", text):
        return "Seorang laki-laki", False
    if re.search(r"\blansia\b|\bnenek\b|\bkakek\b", text):
        return "Seorang lansia", False
    if re.search(r"\btetangga\b", text) and "saya" not in inst.lower()[:40]:
        return "Seorang pasien", False
    return "Seorang pasien", True


def patient_descriptor(row):
    desc, _ = identify_patient(row)
    inst = row["instruction"]
    out = row.get("output", "")
    inp = row.get("input", "")
    age = extract_age_broad(inst, out, inp)
    # pregnant: weeks take precedence
    m = re.search(r"hamil\s*(\d+)\s*minggu", (inst + " " + out).lower())
    if m:
        return "Seorang ibu hamil %s minggu" % m.group(1)
    if "hamil" in (inst + " " + out).lower():
        if age is not None:
            return "Seorang ibu hamil %d tahun" % age
        return "Seorang ibu hamil"
    if age is not None:
        # insert the age after 'Seorang <noun>' — the noun may be
        # hyphenated ('laki-laki'); \w+ alone would split it and produce
        # the garbled 'Seorang laki 52 tahun-laki' (pilot #2 bug).
        return re.sub(r"^Seorang ([\w-]+)",
                      r"Seorang \1 %d tahun" % age, desc, count=1)
    return desc


def strip_leading_subject(sentence, is_self):
    """Drop a leading subject/age clause so the predicate can follow
    'datang dengan keluhan'. E.g. 'Saya mengalami luka ...' -> 'luka ...';
    'Saya 36 tahun.' -> '' (dropped, age is in the descriptor)."""
    s = sentence.strip()
    # drop a leading age clause (several surface forms)
    s = AGE_CLAUSE_RE.sub("", s).strip()
    s = AGE_CLAUSE_RE2.sub("", s).strip()
    # drop a bare 'N tahun.' fragment (age already in the descriptor)
    s = re.sub(r"^\d+\s*tahun\.?\s*", "", s).strip()
    # strip a leading comma left behind after removing 'Saya N tahun, ...'
    s = re.sub(r"^[,;]\s*", "", s).strip()
    # 'Saya mengalami/merasakan/menderita X' -> 'X'
    m = re.match(r"^(Saya|Pasien)\s+(mengalami|merasakan|menderita)\s+(.+)$",
                 s, re.I)
    if m:
        return m.group(3)
    # 'Anak saya mengalami X' -> 'X'
    m = re.match(r"^(Anak saya|Anak pasien)\s+(mengalami|merasakan|menderita)\s+(.+)$",
                 s, re.I)
    if m:
        return m.group(3)
    # generic leading 'Saya ' -> drop it (keep the predicate)
    m = re.match(r"^(Saya|Pasien)\s+(.+)$", s, re.I)
    if m:
        return m.group(2)
    m = re.match(r"^(Anak saya|Anak pasien)\s+(.+)$", s, re.I)
    if m:
        return m.group(2)
    return s


# possessive 'saya' after a body-part noun -> drop it (vignette is 3rd person)
POSSESSIVE_BODY = re.compile(
    r"\b(muka|wajah|badan|tangan|kaki|kepala|perut|dada|mata|telinga|hidung|"
    r"mulut|lidah|gigi|kulit|punggung|pinggang|leher|lutut|jari)\s+saya\b", re.I)
# family possessive in the body: 'ayah saya' -> 'ayah' (the descriptor
# already identifies the patient; 'saya' has no place in a vignette)
POSSESSIVE_FAMILY = re.compile(
    r"\b(ayah|ibu|anak|istri|suami|kakek|nenek|adik|kakak)\s+saya\b", re.I)


def clean_possessives(text):
    text = POSSESSIVE_BODY.sub(r"\1", text)
    return POSSESSIVE_FAMILY.sub(r"\1", text)


def capfirst(s):
    """Capitalize the first letter of a sentence."""
    if not s:
        return s
    return s[0].upper() + s[1:]


# Question words that mark the start of the ASK (not the clinical facts).
# A question sentence often carries its clinical substance BEFORE the
# question word: 'Kakek saya perokok berat ..., apakah ini ...?' — the
# part before 'apakah' IS the case. Pilot #2 dropped these entirely
# (questions went to 'Pertanyaan:' which the new recipe strips), leaving
# question-heavy rows with an empty case body ('Seorang lansia.').
Q_WORDS_RE = re.compile(
    r"\b(apakah|bagaimana|apa|kapan|di mana|dimana|mengapa|kenapa|berapa|"
    r"siapa|yang mana|adakah|bisakah|bolehkah|haruskah)\b", re.I)
# leading subject/family noun to drop from an extracted fact
FACT_SUBJ_RE = re.compile(
    r"^(kakek|nenek|ayah|ibu|anak|istri|suami|adik|kakak|pasien|saya)"
    r"(\s+saya)?\s+", re.I)


def question_to_case(q):
    """Extract the declarative clinical facts from a question sentence.
    Returns the fact string (or None if the question has no usable fact
    before its question word)."""
    m = Q_WORDS_RE.search(q)
    if not m or m.start() < 20:
        return None
    fact = q[:m.start()].strip(" ,;")
    if len(fact) < 20:
        return None
    fact = strip_leading_subject(fact, True)
    fact = clean_possessives(formalize(fact))
    # drop a leading family/subject noun ('Kakek perokok berat...' ->
    # 'perokok berat...'; the descriptor already says who the patient is)
    fact = FACT_SUBJ_RE.sub("", fact).strip()
    if len(fact) < 20:
        return None
    return capfirst(fact)


# A content sentence that OPENS with a profile/age phrase duplicating the
# descriptor ('Seorang ibu hamil 32 minggu datang dengan keluhan wanita
# hamil 32 minggu, ...') — strip the redundant lead so the body starts
# at the actual complaint.
PROFILE_LEAD_RE = re.compile(
    r"^((wanita|ibu)\s+hamil\s+\d+\s*minggu"
    r"|(bapak-bapak|bapak|ayah|ibu|anak|nenek|kakek|suami|istri)\s+"
    r"(yang\s+)?(ber)?(usia|umur)\s+\d+\s*tahun"
    r"|(bapak-bapak|bapak|ayah|ibu|anak|nenek|kakek|suami|istri)\s+umur\s+\d+\s*tahun"
    r"|memiliki\s+(anak|bayi)\s+(perempuan|laki-laki)?\s*"
    r"(ber)?usia\s+\d+\s*tahun\s+yang"
    r")\s*,?\s*", re.I)


def strip_profile_lead(s):
    return PROFILE_LEAD_RE.sub("", s).strip()


# A row is NOT a patient case when it asks for a resource / general info
# rather than presenting a health problem (e.g. 'Saya perlu model 3D
# jantung untuk edukasi'). For those, the vignette frame does not fit.
NON_CASE_RE = re.compile(
    r"\b(perlu|butuh|mau|mencari)\b.*\b(model|gambar|software|aplikasi|"
    r"anggaran|dana|alat bantu visual|poster|leaflet|brosur)\b", re.I)


def split_sentences(text):
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return [p.strip() for p in parts if p.strip()]


def history_from_input(inp):
    if not inp or not inp.strip():
        return None
    t = inp.strip()
    rest = strip_age_from_text(t)
    rest = re.sub(r"^(dewasa|anak|remaja|lansia)\s*,?\s*", "", rest,
                  flags=re.I).strip(" ,")
    if not rest:
        return None
    low = rest.lower()
    if low.startswith("tidak ada penyakit kronis"):
        return "tidak memiliki penyakit kronis"
    if "keluarga ada riwayat" in low:
        m2 = re.search(r"keluarga ada riwayat\s+(.+)", rest, re.I)
        cond = m2.group(1).strip(" .") if m2 else "penyakit"
        return "keluarga memiliki riwayat %s" % cond
    if low.startswith("khawatir karena"):
        why = rest[len("khawatir karena"):].strip()
        why = re.sub(r"\bkeluarga\b", "keluarga pasien", why, flags=re.I)
        return "khawatir karena %s" % why
    if low.startswith("sering"):
        return "sering %s" % rest[len("sering"):].strip()
    return rest


def to_vignette(row):
    inst = formalize(row["instruction"].strip())
    out = row.get("output", "")
    inp = (row.get("input") or "").strip()
    _, is_self = identify_patient(row)
    sents = split_sentences(inst)
    questions = [s for s in sents if s.endswith("?")]
    statements = [s for s in sents if not s.endswith("?")]
    # drop speaker-framing sentences ('saya mau konsultasi/tanya soal X')
    # — they are not clinical content; the patient is the person asked about
    statements = [s for s in statements if not FRAMING_RE.match(s)]
    # NON-CASE rows (resource / general-info requests, not a health problem):
    # no vignette frame fits — use a formal information-request format.
    if NON_CASE_RE.search(inst):
        qs = " ".join(formalize(q) for q in questions) if questions else ""
        body = " ".join(clean_possessives(formalize(s))
                        for s in statements if s)
        text = (body + " " + qs).strip() if body else qs
        text = re.sub(r"\s+", " ", text).strip()
        if text:
            return "Permintaan informasi: " + text[0].upper() + text[1:]
        return row["instruction"]
    # content sentences -> complaint/course (drop leading subject)
    content = []
    for s in statements:
        s2 = strip_leading_subject(s, is_self)
        s2 = clean_possessives(formalize(s2))
        if s2:
            content.append(capfirst(s2))
    # drop a trailing age-only fragment if it slipped through
    content = [c for c in content if not re.match(
        r"^(ber)?usia\s+\d+\s*tahun\.?$", c, re.I)
        and not re.match(r"^\d+\s*tahun\.?$", c)]
    # PILOT #3 FIX — content loss: if the statements yielded almost no
    # case body (the instruction is one long question), recover the
    # clinical facts from the question sentences (the part before the
    # question word). Without this, question-heavy rows get a bare
    # descriptor ('Seorang lansia.') and no case at all.
    if len(" ".join(content)) < 80:
        for q in questions:
            fact = question_to_case(q)
            if fact and fact.lower() not in " ".join(content).lower():
                content.append(fact)
    # strip a redundant profile/age lead from the FIRST content sentence
    # (it duplicates the descriptor, e.g. 'wanita hamil 32 minggu').
    if content:
        content[0] = capfirst(strip_profile_lead(content[0]))
        content = [c for c in content if c]
    desc = patient_descriptor(row)
    history = history_from_input(inp)
    parts = []
    if content:
        body = " ".join(content)
        # lowercase the first letter of the body after 'keluhan'
        body = body[0].lower() + body[1:] if body else body
        parts.append("%s datang dengan keluhan %s" % (desc, body))
    else:
        parts.append(desc + ".")
    if history:
        # skip the history clause if it is already in the body
        if history.lower().rstrip(".") not in " ".join(content).lower():
            parts.append("Riwayat: %s." % history)
    if questions:
        qs = " ".join(formalize(q) for q in questions)
        parts.append("Pertanyaan: %s" % qs)
    vig = " ".join(parts)
    vig = re.sub(r"\s+", " ", vig).strip()
    # ensure the vignette ends with terminal punctuation
    if vig and vig[-1] not in ".!?":
        vig += "."
    if len(vig) < 40:
        return row["instruction"]
    return vig


def main():
    rows = [json.loads(l) for l in open(SRC, encoding="utf-8")]
    out_rows = []
    for r in rows:
        nr = dict(r)
        nr["instruction"] = to_vignette(r)
        out_rows.append(nr)
    with open(DST, "w", encoding="utf-8") as f:
        for r in out_rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    import statistics
    before = [len(r["instruction"]) for r in rows]
    after = [len(r["instruction"]) for r in out_rows]
    print("rows:", len(out_rows))
    print("instruction chars: median %.0f -> %.0f, mean %.1f -> %.1f, "
          "min %d -> %d" % (
              statistics.median(before), statistics.median(after),
              statistics.mean(before), statistics.mean(after),
              min(before), min(after)))
    print("changed:", sum(1 for a, b in zip(rows, out_rows)
                          if a["instruction"] != b["instruction"]))
    print("wrote", DST)


if __name__ == "__main__":
    main()
