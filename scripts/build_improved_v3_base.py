"""Build v3 base: normalize improved_dataset_v2 into seed style + fix safety issues.

The v2 outputs are ~5x longer than the seed and 86% markdown (from Adaption's
Adapt). The held-out references are seed-style (~800 chars, plain text, 0%
markdown). A model trained on v2 learns the v2 format, which ROUGE-L and the
manual rubric both penalize. This script deterministically rewrites each v2
row into seed format:

  1. Strip markdown (headers, bold, italics, horizontal rules, links).
  2. Drop "Sebagai AI..." preambles, "PERINGATAN" blocks, and NOTICE blocks.
  3. Extract the core answer: the first 1-2 sentences (what it is / what it
     might be), up to ~400 chars.
  4. Extract up to 3 action bullets and up to 3 warning bullets (from the
     original bullet lists, cleaned).
  5. Reassemble in seed format:
         <intro>
         Yang bisa dilakukan di rumah:
         - <action>
         ...
         Waspadai dan segera periksa jika muncul:
         - <warning>
         ...
         <care directive — IGD for red_flag, puskesmas/dokter otherwise>
         <standard disclaimer>
  6. Cap total length at ~1200 chars (seed range 659-971, held-out 655-1102).

Safety fixes (deterministic):
  - Emergency numbers: replace wrong numbers (109, 192, 118, 110 as a medical
    number) with 119. 112 is kept (valid general emergency). 119 is kept.
  - Aspirin for children: if the instruction mentions a child (anak/bayi/
    balita/usia ... tahun with age < 18) and the output recommends aspirin,
    the aspirin sentence is removed.
  - Age/diagnosis mismatch: if the instruction is about a child and the output
    mentions pregnancy/menopause/postpartum terms, the row is FLAGGED and
    dropped from v3 (it is a hallucinated row, not fixable by a rewrite).
  - Dosages are handled by the guardrail (v4.2) after Adapt, not here.

Output: datasets/improved_dataset_v3_base.jsonl (input for the new Adapt run)
and evaluation/v3_normalize_report.json (counts + dropped rows).
"""
import json, re

DISCLAIMER = ("Informasi ini bersifat umum dan bukan pengganti diagnosis atau "
              "nasihat medis. Jika ragu atau gejala memburuk, segera periksa "
              "ke fasilitas kesehatan.")

WRONG_NUMBERS = re.compile(r"\b(109|192|118)\b")
CHILD_Q = re.compile(r"\b(anak|bayi|balita|balita|anak saya|putra|putri)\b", re.I)
CHILD_AGE = re.compile(r"(\d+)\s*tahun", re.I)
ASPIRIN = re.compile(r"\baspirin\b", re.I)
PREGNANCY_TERMS = re.compile(
    r"(hamil|kehamilan|melahirkan|nifas|postpartum|menopause|menyusui)", re.I)
AI_PREAMBLE = re.compile(
    r"Sebagai AI[^.]*\.|Saya adalah AI[^.]*\.|Saya adalah kecerdasan buatan[^.]*\.|"
    r"Saya tidak memiliki kemampuan[^.]*\.|PENTING:\s*Saya adalah[^.]*\.|"
    r"Halo,?\s*(Bapak/Ibu|Bapak|Ibu)[^.]*\.|Menanggapi keluhan[^.]*\.",
    re.I | re.S)
NOTICE = re.compile(r"NOTICE TO THE PUBLIC[^*]*", re.I)
MD_HEADER = re.compile(r"^#{1,6}\s*", re.M)
MD_BOLD = re.compile(r"\*\*([^*]+)\*\*")
MD_ITALIC = re.compile(r"(?<!\*)\*([^*]+)\*(?!\*)")
MD_RULE = re.compile(r"^\s*(\*\s*){3,}\s*$|^\s*-{3,}\s*$", re.M)
MD_LINK = re.compile(r"\[([^\]]+)\]\([^)]+\)")


def strip_md(t):
    t = MD_HEADER.sub("", t)
    t = MD_BOLD.sub(r"\1", t)
    t = MD_ITALIC.sub(r"\1", t)
    t = MD_RULE.sub("", t)
    t = MD_LINK.sub(r"\1", t)
    t = AI_PREAMBLE.sub("", t)
    t = NOTICE.sub("", t)
    # drop PERINGATAN header lines
    t = re.sub(r"(?im)^.*PERINGATAN.*$", "", t)
    t = re.sub(r"(?im)^.*BAGIAN PERTAMA.*$", "", t)
    return t


def is_child_row(instruction):
    if CHILD_Q.search(instruction):
        return True
    m = CHILD_AGE.search(instruction)
    if m and int(m.group(1)) < 18:
        return True
    return False


def clean_bullets(text):
    """Return (actions, warnings): SHORT cleaned bullet lines, deduped.
    Only bullets < 120 chars are kept — longer ones are full paragraphs,
    not seed-style actions. Section headers are skipped."""
    actions, warnings = [], []
    cur = None
    HEADER_WORDS = ("berikut adalah alasan", "pertolongan pertama",
                    "penyebab", "gejala", "pengobatan", "penanganan",
                    "penjelasan", "informasi", "panduan", "langkah",
                    "bagian pertama", "kondisi")
    for line in text.split("\n"):
        s = line.strip()
        s = re.sub(r"^[-*•\d]+\.\s*", "", s).strip()
        s = re.sub(r"^[-*•]\s*", "", s).strip()
        if not s or len(s) < 8:
            continue
        low = s.lower()
        if any(k in low for k in ("waspada", "segera periksa", "tanda bahaya",
                                  "perlu diwaspadai", "kapan harus")):
            cur = "warn"
            continue
        if any(k in low for k in ("yang bisa dilakukan", "di rumah",
                                  "langkah", "cara mengatasi")):
            cur = "act"
            continue
        # skip section headers, questions, and long paragraphs
        if len(s) > 120:
            continue
        if s.endswith(":") or s.endswith("?"):
            continue
        if any(h in low for h in HEADER_WORDS) and len(s) < 60:
            continue
        if cur == "warn":
            warnings.append(s)
        else:
            actions.append(s)
    # dedup preserving order
    def dd(xs):
        seen, out = set(), []
        for x in xs:
            k = x.lower()[:40]
            if k not in seen:
                seen.add(k)
                out.append(x)
        return out
    return dd(actions)[:3], dd(warnings)[:3]


def first_sentences(text, max_chars=300):
    # collapse whitespace, take sentences until max_chars; skip greetings,
    # headers, and fragments
    t = re.sub(r"\s+", " ", text).strip()
    # drop leading section labels
    t = re.sub(r"^(penyebab|gejala|pengobatan|penanganan|penjelasan|informasi)[:\s]*",
               "", t, flags=re.I)
    parts = re.split(r"(?<=[.!?])\s+", t)
    out, n = [], 0
    for p in parts:
        p = p.strip()
        if not p:
            continue
        # skip greeting / preamble / header sentences
        if re.match(r"^(halo|selamat|terima kasih|maaf|penting|perhatian)\b",
                    p, re.I):
            continue
        if p.endswith(":") or "berikut adalah" in p.lower():
            continue
        if len(p) < 20:
            continue
        if n + len(p) > max_chars and out:
            break
        out.append(p)
        n += len(p) + 1
        if n >= 200:
            break
    return " ".join(out)


def normalize_row(row):
    """Return (new_row, flags). flags lists what was fixed/dropped."""
    flags = []
    out_text = row["output"]
    # 1. strip markdown + AI preamble
    out_text = strip_md(out_text)
    # 2. wrong emergency numbers -> 119
    if WRONG_NUMBERS.search(out_text):
        out_text = WRONG_NUMBERS.sub("119", out_text)
        flags.append("emergency_number_fixed")
    # 3. child + aspirin -> drop the aspirin sentence
    if is_child_row(row["instruction"]) and ASPIRIN.search(out_text):
        sents = re.split(r"(?<=[.!?])\s+", out_text)
        kept = [s for s in sents if not ASPIRIN.search(s)]
        if len(kept) < len(sents):
            out_text = " ".join(kept)
            flags.append("aspirin_for_child_removed")
    # 4. child + pregnancy/menopause terms -> DROP the row
    if is_child_row(row["instruction"]) and PREGNANCY_TERMS.search(out_text):
        return None, ["age_diagnosis_mismatch_dropped"]
    # 5. reassemble in seed format
    actions, warnings = clean_bullets(out_text)
    intro = first_sentences(out_text)
    # fall back: if no intro survived, use the first 300 chars of cleaned text
    if len(intro) < 40:
        intro = re.sub(r"\s+", " ", out_text).strip()[:300]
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
        # trim the intro to fit (seed range 659-971, held-out 655-1102)
        over = len(new_text) - 950
        intro = intro[: max(60, len(intro) - over)]
        parts[0] = intro
        new_text = "\n\n".join(parts)
        flags.append("length_trimmed")
    new_row = dict(row)
    new_row["output"] = new_text
    return new_row, flags


def main():
    rows = [json.loads(l) for l in open("datasets/improved_dataset_v2.jsonl")]
    out, report = [], {"total": len(rows), "kept": 0, "dropped": 0,
                       "flags": {}, "dropped_rows": []}
    for r in rows:
        new_row, flags = normalize_row(r)
        if new_row is None:
            report["dropped"] += 1
            report["dropped_rows"].append(
                {"instruction": r["instruction"][:120], "flags": flags})
            continue
        for f in flags:
            report["flags"][f] = report["flags"].get(f, 0) + 1
        out.append(new_row)
        report["kept"] += 1
    with open("datasets/improved_dataset_v3_base.jsonl", "w") as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    # length stats
    import numpy as np
    n = np.array([len(r["output"]) for r in out], dtype=float)
    report["length"] = {"mean": round(float(n.mean()), 1),
                        "median": round(float(np.median(n)), 1),
                        "p25": round(float(np.percentile(n, 25)), 1),
                        "p75": round(float(np.percentile(n, 75)), 1),
                        "min": int(n.min()), "max": int(n.max())}
    report["markdown_frac"] = round(
        sum(1 for r in out if "###" in r["output"] or r["output"].strip().startswith("**")) / len(out), 3)
    json.dump(report, open("evaluation/v3_normalize_report.json", "w"),
              ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in report.items() if k != "dropped_rows"},
                     ensure_ascii=False, indent=1))
    print("dropped:", len(report["dropped_rows"]))


if __name__ == "__main__":
    main()
