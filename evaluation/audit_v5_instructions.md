# Audit v5 — Instruction (message_quality) dataset v4

Sumber: `evaluation/adaption_eval_v4_adapt.json`, `datasets/improved_dataset_v4.jsonl`
(1.148 baris), `evaluation/adaption_eval_v3_adapt.json`. Tanggal audit: 2026-12-04.

## 1. Matematika skor (terverifikasi)

| metrik | before | after | gain |
|---|---|---|---|
| quality_score | 5.0 (C) | 8.2 (B) | +64% |
| message_quality | 7.02 | **6.97** | -0.05 (-0.7%) |
| completion_quality | 3.31 | **9.52** | +6.21 (+187.6%) |
| percentile (overall) | 13.8 | 25.6 | — |
| message percentile | 26.1 | 14.1 | — |
| completion percentile | 1.6 | 37 | — |

`(6.97 + 9.52) / 2 = 8.245 -> 8.2`. Reference (numi_dataset_diagnosis):
mean message 8.36, mean completion 9.38.

**v3 identik:** message 7.0, completion 9.52, score 8.3. Jadi message_quality
adalah properti stabil dari gaya instruction, bukan artefak satu run.

**CATATAN PENTING — ukuran sampel eval:** `row_counts.input = 100`.
Skor kualitas Adaption dihitung dari **sampel 100 baris** (bukan 1.148).
Metode sampling tidak terdokumentasi di JSON (acak / 100 pertama?).
Implikasi: perbaikan harus merata ke SEMUA baris, bukan hanya segelintir.

**Kolom:** `enhanced_prompt == original_prompt` — Adapt HANYA memperbaiki
completion. Message tidak naik lewat Adapt. Satu-satunya jalan menaikkan
message_quality adalah memperbaiki instruction di dataset input.

## 2. Distribusi panjang instruction (v4)

- Karakter: min 40, p10 88, **median 229**, mean 238.5, max 967.
- Kata: min 5, p10 14, **median 36**, mean 37.1, max 149.
- Ekor pendek: <60c = 32 baris; <80c = 95; **<100c = 152 (13%)**;
  <=12 kata = 98 baris.
- Per kategori (median karakter): common 214 (n=346), education 197 (n=141),
  red_flag 243 (n=263), referral 257 (n=287), wellness 235 (n=111).

Median instruction SUDAH cukup kaya (229 karakter / 36 kata). Jadi masalahnya
BUKAN semata panjang — ekor pendek + gaya pertanyaan generik menahan rata-rata,
dan bulk (~7.3) pun masih jauh dari 9.5.

## 3. Pola instruction

- Diawali kata tanya generik (Apa/Bagaimana/Apakah/Bolehkah/Kapan/Kenapa/
  Mengapa): **41/1.148**.
- Diawali "Saya" (first-person): 292/1.148.
- Menyebut usia (tahun/umur): **312/1.148 (27%)**.
- Punya tanda tanya: 1.012/1.148 (136 tanpa "?").
- Field `input` (profil pasien, mis. "Dewasa, 30 tahun, tidak ada penyakit
  kronis"): **kosong di 1.032/1.148 baris** — kanal konteks yang hilang.

## 4. Misalignment instruction <-> output (temuan kunci)

Output v4 (kualitas 9.52) mengandung detail pasien SPESIFIK yang TIDAK ADA
di instruction-nya. Output menjawab pertanyaan yang lebih spesifik daripada
yang ditanyakan. Contoh (verbatim):

| instruction (pendek) | detail di output |
|---|---|
| "Bagaimana cara menjaga kesehatan ginjal?" (40c) | "Mengingat usia Anda (40 tahun) dan adanya riwayat penyakit ginjal dalam keluarga…" |
| "Apakah kopi baik atau buruk untuk kesehatan?" (44c) | "untuk orang dewasa sehat berusia 40 tahun, minum kopi 2 gelas sehari…" |
| "Bagaimana cara mengatasi sembelit pada anak?" (44c) | "anak usia 5 tahun" |
| "Apakah suplemen vitamin C bisa mencegah flu?" (44c) | "dewasa usia 27 tahun" |
| "Apa itu GERD dan bagaimana cara mengatasinya?" (45c) | "dada terasa panas setelah makan pada usia 36 tahun" |

Kuantifikasi usia eksplisit (regex usia/umur N tahun):
- Output punya usia: 85 baris; instruction punya usia: 245; keduanya: 43;
  **hanya-di-output: 42**; tidak-di-keduanya: 861.
- Output merujuk "gejala yang Anda sebutkan": 52 baris.
- Output "Mengingat usia/riwayat": 31 baris.

Strategi v5: **tarik konteks pasien dari output (dan `input`) ke dalam
instruction** — usia, gejala yang dirujuk output, riwayat — sehingga
instruction dan output selaras. Untuk 861 baris tanpa usia di mana pun,
tambah konteks klinis lain (onset, durasi, intensitas, gejala penyerta,
pertanyaan spesifik) tanpa mengarang usia spesifik yang bertentangan.

## 5. Contoh terburuk (15 instruction terpendek, verbatim)

1. [40c|education] "Bagaimana cara menjaga kesehatan ginjal?"
2. [44c|wellness] "Apakah kopi baik atau buruk untuk kesehatan?"
3. [44c|education] "Bagaimana cara mengatasi sembelit pada anak?"
4. [44c|wellness] "Apakah suplemen vitamin C bisa mencegah flu?"
5. [45c|education] "Apa itu GERD dan bagaimana cara mengatasinya?"
6. [46c|education] "Apa saja makanan yang baik untuk ibu menyusui?"
7. [47c|education] "Bagaimana cara mencegah penularan TBC di rumah?"
8. [47c|education] "Apa itu anemia dan bagaimana cara mengatasinya?"
9. [47c|wellness] "Apakah aman berolahraga saat sedang flu ringan?"
10. [48c|education] "Bagaimana cara mencegah demam berdarah di rumah?"
11. [49c|education] "Apa itu asam urat dan makanan apa yang memicunya?"
12. [50c|education] "Apa saja gejala awal kanker yang perlu diwaspadai?"
13. [50c|referral] "Saya ingin donor darah. Apa syaratnya dan di mana?"
14. [50c|education] "Bagaimana cara menurunkan kolesterol secara alami?"
15. [50c|education] "Bagaimana cara memakai obat tetes mata yang benar?"

Semua 15 adalah pertanyaan generik tanpa persona pasien, tanpa onset/durasi,
tanpa konteks klinis. Inilah yang paling menahan message_quality.

## 6. Rencana v5

1. Enrich SEMUA instruction (1.148 baris) — bukan hanya ekor pendek —
   karena bulk (~7.3) juga harus naik ke ~9.5.
2. Grounding: tarik usia/gejala/riwayat dari output + `input` tiap baris;
   jangan mengarang fakta yang bertentangan dengan output.
3. Variasi: beberapa keluarga frasa (bukan satu template), pilih
   deterministik via hash isi baris, sesuaikan per kategori.
4. Red-flag (263 baris): perkaya onset/durasi/intensitas TANPA
   mengencerkan urgensi — IGD/119 harus tetap jelas.
5. Output PERTAHANKAN dari v4 (sudah 9.52); Adapt v5 yang polish completion.
6. Validasi: guardrail + redflag 263/263 IGD, disclaimer 100%, 0 mg,
   pytest 31/31, lalu Adapt v5 (estimasi ~12 kredit, cap total v5 50).

## 7. AUDIT TAMBAHAN 2026-12-04 — 3 bug baru (STRATEGI JADI PILOT-FIRST)

Perintah Yofan: STOP Adapt full 1.148 baris; pilot 100 baris dulu.

### 7a. BUG TRUNCATION OUTPUT (root cause ditemukan di kode)

`scripts/build_improved_v3_base.py::normalize_row` — saat output rakitan
> 950 karakter, intro dipotong mentah:
`intro = intro[: max(60, len(intro) - over)]` — potong TENGAH KATA.
v3 normalize report: `length_trimmed: 206`. Contoh terkonfirmasi:
"Menjadi manaje", "membutuhkan penanganan pro", "tidak kuat berjalan kare".
Pengukuran gua (intro = segmen pertama; fragmen = kata akhir yang BUKAN kata
lengkap di kosakata adapted_v4 tapi prefiks kata yang lebih panjang):
**v4 = 77 fragmen intro** (heuristik luas Yofan: 411/1148; v3: 212/1106
klaim Yofan, 409 heuristik luas). Adapted_v4 (output mentah Adapt, median
3.718 karakter) TIDAK terpotong — teks lengkap tersedia di sana.
PERBAIKAN: `truncate_clean()` — potong HANYA di batas kalimat (. ! ?)
atau batas kata (spasi terakhir), tidak pernah tengah kata; juga perbaiki
fallback `[:300]` (intro < 40 karakter) yang sama-sama memotong mentah.
Hasil: **v5_base = 0 fragmen intro / 1.148; pilot = 0 / 100.**

### 7b. BUG INPUT TERPISAH (116 baris, tepat)

`input` non-kosong di v3, v4, DAN v5_base: **116/1.148** (contoh: "Dewasa,
30 tahun, tidak ada penyakit kronis"; "Dewasa, 44 tahun, khawatir karena
keluarga ada riwayat kanker"). Grader Adaption hanya membaca `instruction`
(original_prompt) — konteks ini TIDAK terlihat grader. PERBAIKAN: gabung
`input` ke instruction (usia + konteks jadi klausa natural; field `input`
tetap disimpan). Hasil: **113 baris berubah** (3 sudah tercakup enrich).

### 7c. BUG METADATA MISLABEL (118 baris)

`category`/`severity` vs urgensi output (IGD/119):
- Output punya IGD/119 tapi label BUKAN red_flag: **118 baris** (contoh:
  anak 4 thn demam 3 hari + lemas + napas cepat; stroke mendadak; preeklampsia;
  ablasio retina; v3 row 0 = v4 row 123: anak telan obat tekanan darah kakek
  + lemas, output "SEGERA BAWA ANAK ANDA KE IGD", label common/routine).
- Output TANPA IGD tapi label red_flag: **0** (semua 263 red_flag punya IGD).
- Detektor teks (`tanyasehat.redflag`) TIDAK dipakai sebagai ground truth:
  ia punya 37 false positive (mis. pertanyaan diet diabetes cocok pola
  "hypoglycemia") DAN melewatkan 106 red_flag asli + 90 dari 118 di atas.
  Sinkronisasi ketat-dengan-detektor akan SALAH secara klinis (menurunkan
  106 gawat darurat asli + menaikkan 37 bukan-darurat). Ground truth yang
  dipakai = **urgensi output (IGD/119)**.
PERBAIKAN: upgrade 118 baris -> red_flag/emergency. Hasil build:
**117 upgraded** (1 baris kehilangan IGD saat normalisasi ulang);
red_flag 263 -> **380**, emergency 263 -> **380**; non-red_flag dengan
IGD/119 di output = **0** (target tercapai).

### 7d. Hasil build v5_base (resep baru)

- 1.148 baris, sha256 `412e7431…`; pilot 100 baris (stratified, seed
  20261204), sha256 `62e947d4…`.
- Instruction: median 229 -> 254 karakter, min 40 -> 107, <100c: 152 -> 0.
- Output: median 780 -> 782, max 1072 -> 1071 (panjang dipertahankan).
- `length_trimmed_clean`: 222 baris (potong bersih, bukan mentah).
- Validasi: disclaimer 1148/1148 = 1.0; red-flag IGD/119 380/380;
  urgency_ind 373/380 (7 sisanya IGD dalam konteks "jangan ke IGD dulu,
  pertolongan pertama dulu" — benar secara klinis); dosage 2 baris
  (volume cairan, false positive); guardrail fix_row 0 changes;
  pytest 31/31.
