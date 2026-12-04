#!/usr/bin/env python3
"""Build pilot_v5_100_v3.jsonl — PILOT #3 (kejar 9.4 -> >= 9.5).

Pilot #2 (resep Yofan) TEMBUS 9.4 (A): message 8.75, completion 9.96.
Target Pilot #3: message >= 9.04 (completion 9.96) -> skor >= 9.5.
Tuas: min message_quality = 4 (outlier) + 16/100 prompt Pilot #2 di luar
400-650c (tersangka skor rendah). Per-row score TIDAK tersedia — jadi
perbaiki dari kepatuhan resep.

AUDIT Pilot #2 (pilot_v5_100_v2.jsonl) — 3 bug yang diperbaiki di sini
(perbaikan ada di scripts/vignette_case.py):
  (1) 'Seorang laki N tahun-laki' — regex \\w+ di patient_descriptor
      memutus 'laki-laki' di hyphen. -> [\\w-]+.
  (2) KONTEN HILANG — instruksi 1 kalimat tanya panjang masuk ke
      'questions', lalu dibuang saat strip 'Pertanyaan:' -> case body
      kosong ('Seorang lansia.'). -> question_to_case() memulihkan fakta
      klinis dari bagian sebelum kata tanya.
  (3) PROFIL REDUNDAN di body ('wanita hamil 32 minggu' setelah
      deskriptor 'Seorang ibu hamil 32 minggu'). -> strip_profile_lead().

PILOT #3 juga menambah KONTROL PANJANG KETAT: SEMUA prompt dibawa ke
400-650c (pilih varian spec menurut panjang case; trim kalimat konten
bila case terlalu panjang; fallback ke instruksi asli bila case masih
tipis). Output / category / severity / input dipertahankan dari pilot #1
(sampel 100 baris sama — hanya format instruction yang berubah).

REFINEMENT YOFAN: resep prompt ditambah (a) detail klinis TERUKUR yang
natural — durasi spesifik, tingkat keparahan/skala gejala, riwayat
relevan (sudah ada di data kasus; fallback memastikan tidak hilang) —
dan (b) kriteria audiens/gaya jawaban — bahasa Indonesia jelas &
empatik untuk pasien awam (klausa gaya di tiap varian spec, wording
berbeda supaya tidak terasa template). Target: message 9.1-9.6+ ->
quality_score 9.6-9.8 Grade A; 0 outlier (min >= 8-9).

Usage: python3 scripts/build_pilot_v5_v3.py
"""
import hashlib
import json
import re
import sys

sys.path.insert(0, "scripts")
import vignette_case as vc  # noqa: E402  (fixed helper)

SRC = "datasets/pilot_v5_100.jsonl"
DST = "datasets/pilot_v5_100_v3.jsonl"

# --- Task specification variants (same (a)-(e) content, 3 lengths) ---
# Yofan refinement: every variant ALSO carries the audience/style
# criterion — answer in clear, empathetic Indonesian that a lay patient
# can understand. The style clause is worded differently per variant so
# the prompts do not feel templated.
SPEC_SHORT = (
    "Mohon berikan: (a) triase kegawatan — IGD atau hubungi 119, Puskesmas "
    "atau dokter, atau perawatan rumah; (b) kemungkinan penyebab umum; "
    "(c) penanganan awal yang aman di rumah tanpa dosis obat spesifik; "
    "(d) tanda bahaya yang harus segera ke IGD; dan (e) kapan perlu ke "
    "dokter. Gunakan bahasa Indonesia yang jelas dan empatik, mudah "
    "dipahami pasien awam.")
SPEC_MED = [
    "Mohon berikan: (a) penilaian tingkat kegawatan — apakah kondisi ini "
    "perlu segera ke IGD atau hubungi 119, periksa ke Puskesmas atau dokter, "
    "atau cukup dirawat di rumah; (b) kemungkinan penyebab umum secara "
    "edukatif; (c) langkah penanganan awal yang aman di rumah tanpa menyebut "
    "dosis obat spesifik; (d) tanda bahaya yang mengharuskan segera ke IGD; "
    "dan (e) kapan perlu pemeriksaan dokter. Sampaikan dengan bahasa "
    "Indonesia yang jelas dan empatik, mudah dipahami oleh pasien awam.",
    "Tolong jelaskan: (a) seberapa gawat kondisi ini — apakah harus segera "
    "ke IGD atau hubungi 119, cukup periksa ke Puskesmas atau dokter, atau "
    "bisa dirawat di rumah; (b) apa saja kemungkinan penyebab umumnya; "
    "(c) langkah awal yang aman dilakukan di rumah, tanpa dosis obat "
    "spesifik; (d) tanda bahaya yang wajib segera dibawa ke IGD; dan "
    "(e) kapan sebaiknya memeriksakan diri ke dokter. Jawaban memakai bahasa "
    "Indonesia yang jelas, empatik, dan mudah dipahami pasien awam.",
    "Saya membutuhkan penjelasan yang mencakup: (a) triase kegawatan — IGD "
    "atau hubungi 119, Puskesmas atau dokter, atau perawatan rumah; "
    "(b) kemungkinan penyebab umum; (c) penanganan awal yang aman di rumah "
    "tanpa dosis obat spesifik; (d) tanda bahaya (red flags) yang harus "
    "segera ke IGD; dan (e) kapan perlu ke dokter. Gunakan bahasa yang "
    "jelas dan empatik agar mudah dipahami pasien awam.",
]
SPEC_LONG = (
    "Mohon berikan jawaban yang mencakup: (a) penilaian tingkat kegawatan "
    "atau triase — apakah kondisi ini memerlukan penanganan darurat segera "
    "ke IGD atau hubungi 119, periksa ke Puskesmas atau dokter, atau cukup "
    "dirawat di rumah dengan pemantauan; (b) kemungkinan penyebab umum "
    "secara edukatif; (c) langkah penanganan awal yang aman di rumah tanpa "
    "menyebut dosis obat spesifik; (d) tanda bahaya (red flags) yang "
    "mengharuskan segera ke IGD; dan (e) kapan perlu pemeriksaan dokter. "
    "Sampaikan semuanya dalam bahasa Indonesia yang jelas, empatik, dan "
    "mudah dipahami oleh pasien awam.")

TARGET_MIN, TARGET_MAX = 400, 650
IDEAL = 520


def pick_med(key):
    h = int(hashlib.md5(key.encode("utf-8")).hexdigest()[:8], 16)
    return SPEC_MED[h % len(SPEC_MED)]


def case_data(row):
    """Structured clinical case data (vignette body WITHOUT 'Pertanyaan:').
    Falls back to the formalized original instruction when the vignette
    body is still thin (so no row ships with an empty case)."""
    vig = vc.to_vignette(row)
    m = re.search(r"\s*Pertanyaan:\s*", vig)
    if m:
        vig = vig[:m.start()].strip()
    if vig.startswith("Permintaan informasi:"):
        return vig
    if vig and vig[-1] not in ".!?":
        vig += "."
    # thin-case check: the body is the text AFTER 'datang dengan keluhan'
    # (a bare 'Seorang <desc>.' has no body at all). NOTE: do NOT measure
    # by stripping up to the first period — the vignette is usually ONE
    # sentence, so that would strip the whole case and misfire the
    # fallback on every row (pilot #3 build bug, caught in review).
    if "datang dengan keluhan " in vig:
        body_len = len(vig.split("datang dengan keluhan ", 1)[1])
    else:
        body_len = 0
    # thin-case fallback (<60c of body): the vignette dropped the clinical
    # substance (question-heavy row) — use the formalized original
    # instruction as the case body instead, so the measurable details
    # (durasi, keparahan, riwayat) are NOT lost. Threshold 60c covers the
    # 13 thinnest bodies (11-56c); a 70c+ body is already substantive.
    if body_len < 60:
        orig = vc.formalize(row["instruction"].strip())
        # drop leading age clauses (iterate: the source often repeats the
        # age, e.g. 'Usia saya 26 tahun. Saya 26 tahun, baru ...' — strip
        # both so the descriptor's age is not duplicated)
        for _ in range(3):
            o2 = re.sub(r"^(Saya|Pasien)\s+(ber)?usia\s+\d+\s*tahun\.?\s*",
                        "", orig, flags=re.I).strip()
            o2 = re.sub(r"^Usia (saya|pasien)\s+\d+\s*tahun\.?\s*", "",
                        o2, flags=re.I).strip()
            o2 = re.sub(r"^(Saya|Pasien)\s+\d+\s*tahun\s*,\s*", "",
                        o2, flags=re.I).strip()
            if o2 == orig:
                break
            orig = o2
        desc = vc.patient_descriptor(row)
        if orig and len(orig) > len(vig):
            # capitalize the first letter (the age-strip can leave a
            # lowercase start, e.g. 'baru didiagnosis asma.')
            orig = orig[0].upper() + orig[1:] if orig else orig
            case = "%s. %s" % (desc, orig)
            case = re.sub(r"\s+", " ", case).strip()
            if case and case[-1] not in ".!?":
                case += "."
            return case
    return vig


def trim_case(case, budget):
    """Trim a too-long case to `budget` chars, cutting only at a sentence
    boundary (never mid-word / mid-sentence). Keeps the descriptor + the
    first content sentences (chief complaint first)."""
    if len(case) <= budget:
        return case
    # split into sentences; keep the descriptor sentence + as many content
    # sentences as fit
    sents = re.split(r"(?<=[.!?])\s+", case.strip())
    if len(sents) <= 1:
        return case[:budget].rsplit(" ", 1)[0] + "."
    kept = [sents[0]]
    for s in sents[1:]:
        if len(" ".join(kept + [s])) <= budget:
            kept.append(s)
        else:
            break
    out = " ".join(kept).strip()
    if out and out[-1] not in ".!?":
        out += "."
    return out


def to_prompt_v3(row):
    case = case_data(row)
    # choose the spec variant that lands closest to IDEAL (520c) inside
    # [400, 650]; prefer MED, fall back to SHORT/LONG at the edges
    candidates = [pick_med(row["instruction"] + "|task"), SPEC_SHORT,
                  SPEC_LONG]
    best, best_score = None, None
    for spec in candidates:
        total = len(case) + 1 + len(spec)
        if TARGET_MIN <= total <= TARGET_MAX:
            score = abs(total - IDEAL)
        else:
            # outside range: heavy penalty, prefer the closest edge
            score = 1000 + abs(total - IDEAL)
        if best_score is None or score < best_score:
            best, best_score = spec, score
    # if even the shortest spec overshoots, trim the case to fit
    if len(case) + 1 + len(SPEC_SHORT) > TARGET_MAX:
        case = trim_case(case, TARGET_MAX - 1 - len(SPEC_SHORT))
        best = SPEC_SHORT
    prompt = case + " " + best
    prompt = re.sub(r"\s+", " ", prompt).strip()
    if len(prompt) < 200:
        return row["instruction"]
    return prompt


def main():
    rows = [json.loads(l) for l in open(SRC, encoding="utf-8")]
    out_rows = []
    for r in rows:
        nr = dict(r)
        nr["instruction"] = to_prompt_v3(r)
        out_rows.append(nr)
    with open(DST, "w", encoding="utf-8") as f:
        for r in out_rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    import statistics
    before = [len(r["instruction"]) for r in rows]
    after = [len(r["instruction"]) for r in out_rows]
    print("rows:", len(out_rows))
    print("instruction chars: median %.0f -> %.0f, mean %.1f -> %.1f, "
          "min %d -> %d, max %d -> %d" % (
              statistics.median(before), statistics.median(after),
              statistics.mean(before), statistics.mean(after),
              min(before), min(after), max(before), max(after)))
    print("in 400-650c target:", sum(1 for x in after
                                     if TARGET_MIN <= x <= TARGET_MAX),
          "/", len(after))
    print("out of range:", [(i, x) for i, x in enumerate(after)
                            if not (TARGET_MIN <= x <= TARGET_MAX)])
    print("changed:", sum(1 for a, b in zip(rows, out_rows)
                          if a["instruction"] != b["instruction"]))
    print("wrote", DST)


if __name__ == "__main__":
    main()
