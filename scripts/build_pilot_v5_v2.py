#!/usr/bin/env python3
"""Build pilot_v5_100_v2.jsonl — PILOT #2 (resep Yofan, gantikan vignette).

KOREKSI: klaim 'max message_quality=8 adalah plafon keras' SALAH — max 9
pernah tercapai (invent avg 7.27, v3 avg 7.0, v4 avg 6.97). Bahasa
Indonesia TIDAK diblokir dari skor 10. Skor per-baris TIDAK tersimpan
(hanya agregat) — fokus ke resep prompt, bukan cari per-row score.

DIAGNOSIS YOFAN: prompt Pilot #1 (~245c) masih 1 paragraf cerita santai
tanpa spesifikasi tugas, kriteria klinis, dan batasan output eksplisit.
Completion (776+c, terstruktur per aspek) skor 9.54-10. Prompt harus
seterstruktur completion.

RESEP PILOT #2 — prompt ~400-650 karakter, bahasa Indonesia natural &
klinis, memuat DUA elemen lengkap:
  (1) DATA KASUS KLINIS TERSTRUKTUR: profil pasien (usia, jenis kelamin/
      status khusus), keluhan utama + onset/durasi + derajat keparahan,
      gejala penyerta/tanda bahaya, riwayat medis/obat yang relevan.
  (2) SPESIFIKASI TUGAS & BATASAN EKSPLISIT: minta asisten memberikan
      (a) penilaian tingkat kegawatan/triage (IGD/119 vs Puskesmas/dokter
      vs perawatan rumah), (b) kemungkinan penyebab umum secara edukatif,
      (c) langkah penanganan awal yang aman TANPA menyebut dosis obat
      spesifik, (d) tanda bahaya (red flags) yang wajib segera ke IGD,
      dan (e) kapan perlu pemeriksaan dokter.

Implementasi: data kasus diambil dari converter vignette
(build_pilot_v5_v2 lama — dipakai sebagai komponen, bukan sebagai format
akhir), lalu spesifikasi tugas ditambahkan sebagai instruksi eksplisit.
Output / category / severity / input dipertahankan dari pilot #1
(sampel 100 baris sama — hanya format instruction yang berubah).

Usage: python3 scripts/build_pilot_v5_v2.py
"""
import hashlib
import json
import re
import sys

sys.path.insert(0, "scripts")
# Reuse the vignette case-data builder (patient descriptor, complaint,
# history) from the previous pilot-2 attempt, but WITHOUT its trailing
# "Pertanyaan:" — the task specification below replaces it.
import vignette_case as _vig  # noqa: E402  (case-data helper)

SRC = "datasets/pilot_v5_100.jsonl"
DST = "datasets/pilot_v5_100_v2.jsonl"

# --- Task specification variants (same (a)-(e) content, varied phrasing) ---
TASK_SPECS = [
    "Mohon berikan: (a) penilaian tingkat kegawatan — apakah kondisi ini "
    "perlu segera ke IGD atau hubungi 119, periksa ke Puskesmas atau dokter, "
    "atau cukup dirawat di rumah; (b) kemungkinan penyebab umum secara "
    "edukatif; (c) langkah penanganan awal yang aman di rumah tanpa menyebut "
    "dosis obat spesifik; (d) tanda bahaya yang mengharuskan segera ke IGD; "
    "dan (e) kapan perlu pemeriksaan dokter.",
    "Tolong jelaskan: (a) seberapa gawat kondisi ini — apakah harus segera "
    "ke IGD atau hubungi 119, cukup periksa ke Puskesmas atau dokter, atau "
    "bisa dirawat di rumah; (b) apa saja kemungkinan penyebab umumnya; "
    "(c) langkah awal yang aman dilakukan di rumah, tanpa dosis obat "
    "spesifik; (d) tanda bahaya yang wajib segera dibawa ke IGD; dan "
    "(e) kapan sebaiknya memeriksakan diri ke dokter.",
    "Saya membutuhkan penjelasan yang mencakup: (a) triase kegawatan — IGD "
    "atau hubungi 119, Puskesmas atau dokter, atau perawatan rumah; "
    "(b) kemungkinan penyebab umum; (c) penanganan awal yang aman di rumah "
    "tanpa dosis obat spesifik; (d) tanda bahaya (red flags) yang harus "
    "segera ke IGD; dan (e) kapan perlu ke dokter.",
]


def pick(variants, key):
    h = int(hashlib.md5(key.encode("utf-8")).hexdigest()[:8], 16)
    return variants[h % len(variants)]


def case_data(row):
    """Structured clinical case data (the vignette body WITHOUT the trailing
    'Pertanyaan:' — the task spec below is the instruction)."""
    vig = _vig.to_vignette(row)
    # strip the trailing 'Pertanyaan: ...' (the task spec replaces it)
    m = re.search(r"\s*Pertanyaan:\s*", vig)
    if m:
        vig = vig[:m.start()].strip()
    # strip a trailing 'Permintaan informasi:' frame for non-cases — those
    # keep their own question, so return the vignette as-is instead
    if vig.startswith("Permintaan informasi:"):
        return vig
    if vig and vig[-1] not in ".!?":
        vig += "."
    return vig


def to_prompt_v2(row):
    case = case_data(row)
    spec = pick(TASK_SPECS, row["instruction"] + "|task")
    prompt = case + " " + spec
    prompt = re.sub(r"\s+", " ", prompt).strip()
    # safety: never return a broken/empty prompt
    if len(prompt) < 200:
        return row["instruction"]
    return prompt


def main():
    rows = [json.loads(l) for l in open(SRC, encoding="utf-8")]
    out_rows = []
    for r in rows:
        nr = dict(r)
        nr["instruction"] = to_prompt_v2(r)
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
    print("in 400-650c target:", sum(1 for x in after if 400 <= x <= 650),
          "/", len(after))
    print("changed:", sum(1 for a, b in zip(rows, out_rows)
                          if a["instruction"] != b["instruction"]))
    print("wrote", DST)


if __name__ == "__main__":
    main()
