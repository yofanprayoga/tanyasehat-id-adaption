# TanyaSehat-ID — Fase 2 Plan (Upgrade ke Level Juara 1)

**Status: RENCANA + ESTIMATE — menunggu ACC QC. Belum ada run berbayar baru
yang dijalankan.** Semua angka estimate di bawah ini berasal dari API
Adaption (`estimate=True`, gratis) atau dari dokumentasi resmi, dan
dicatat dengan sumbernya. Satu angka TIDAK BISA didapat dari API
(biaya training AutoScientist) — lihat §4.

## 1. Apa yang dibaca (docs.adaptionlabs.ai, 2026-11-30)

- **Expand your data** (`/adaptive-data/expand-data`):
  `datasets.augment` menambah baris dari curated pool (`domain_rows`,
  `general_rows`) atau menghasilkan baris baru mengikuti gaya dataset
  (`similar_rows`). `translate` (242 bahasa) dan `localize` (bahasa +
  negara) menambah varian bahasa — **tidak relevan** untuk TanyaSehat-ID
  (sudah Bahasa Indonesia, satu bahasa). Semua metode menulis dataset baru
  dan punya mode `estimate=True`.
- **AutoScientist data augmentation** (`/autoscientist/data-augmentation`):
  target rekomendasi **20.000 domain rows** (+40% general rows). Itu target
  dokumen, BUKAN syarat — minimum efektif per model jauh lebih rendah
  (lihat di bawah). Augmentasi di `create` sama operasinya dengan
  `datasets.augment`, tapi diterapkan saat training, bukan menulis dataset.
- **Supported models** (`/autoscientist/supported-models`): minimum baris
  efektif (base + augmentasi) per model: **1.000 rows** untuk model kecil
  (Gemma 3 4B, gpt-oss 20B/120B, Llama 3.3 70B, Qwen 3.5 0.8B/4B/9B),
  **10.000 rows** untuk model besar (Gemma 4 31B, Nemotron, Qwen 122B/35B).
  DPO butuh minimal **12.000 rows**. Model tidak wajib dipilih — kalau
  dihilangkan, AutoScientist memilih sendiri.
- **AutoScientist create** (`/api/.../autoscientist/methods/create`):
  loop iteratif sampai `max_iterations` (default 3, maks 5), berhenti dini
  kalau `target_win_rate` tercapai (default 0.7 model kecil, 0.8 model
  besar). Dataset harus sudah selesai diproses (di-Adapt dulu, atau
  di-ingest mentah dengan kolom prompt/completion). Hasil run:
  `best_win_rate`, `iterations_completed`, `download_available`.
  **Tidak ada parameter `estimate` dan tidak ada field biaya di respons.**
- **Evaluasi model hasil training:** run mengembalikan `best_win_rate`
  (head-to-head vs base model, dihitung platform). Untuk benchmark kita
  sendiri, model hasil training bisa dipanggil lewat
  `client.chat.completions.create(model=<id model hasil training>,
  messages=[...])` — SDK menyediakan endpoint ini; ID model diambil dari
  respons run. Inferensi untuk benchmark (70–100 soal) dilakukan dengan
  cara ini, lalu diskor dengan `check_independent.py` + review manual.

## 2. Saldo saat ini

| item | credits |
|---|---|
| Saldo terverifikasi (2026-11-30, via estimate call gratis) | **978.0** |
| +500 kredit peserta (disebut Yofan "sedang diproses") | **BELUM MASUK** — saldo masih 978, bukan ~1.478 |
| Sudah terpakai sejauh ini (Adapt 2 + Invent 20) | 22 |

## 3. Estimate kredit — data expansion (EXACT, dari API)

| operasi | tarif (terukur) | contoh |
|---|---|---|
| Invent (baris baru, Bahasa Indonesia) | **0,1 kredit/baris** | 500 = 50; 1.000 = 100; 1.500 = 150; 2.000 = 200 |
| Augment `similar_rows` (gaya dataset) | **0,01 kredit/baris** | 500 = 5; 1.000 = 10; 2.000 = 20 |
| Augment `domain_rows` (curated pool) | **0,01 kredit/baris** | 1.000 = 10; 2.000 = 20 |
| Adapt (enhance, tanpa expand) | ~0,014 kredit/baris | 147 baris = 2; ~1.150 baris ≈ 16 |
| Upload dataset ke Adaption | **0** | gratis |
| Guardrail, dedup, leak check, eval lokal | **0** | lokal, tanpa API |

Catatan penting soal kualitas:
- `similar_rows` dan `domain_rows` **10× lebih murah** dari Invent, tapi
  kualitasnya belum terbukti untuk konten medis Indonesia. `domain_rows`
  berasal dari curated pool (kemungkinan besar dominan Bahasa Inggris /
  umum — berisiko merusak konsistensi Bahasa Indonesia). `similar_rows`
  dihasilkan mengikuti gaya dataset (jadi Bahasa Indonesia), tapi
  variasinya mengikuti pola yang sudah ada — kurang beragam dibanding
  Invent yang prompt-nya bisa diarahkan ke subdomain baru.
- **Invent adalah jalur yang terbukti** (200 baris pertama semuanya
  Bahasa Indonesia, 0 baris dosis, dan lolos guardrail). Rekomendasi:
  Invent sebagai tulang punggung ekspansi, `similar_rows` hanya sebagai
  pelengkap murah bila QC setuju.

## 4. Estimate kredit — training AutoScientist (TIDAK BISA DIDAPAT)

**Tidak ada angka.** Alasannya (terverifikasi dari 3 sumber independen):
- API `autoscientist.create` **tidak punya parameter `estimate`**
  (dicek di SDK dan di referensi API resmi).
- Adaption **tidak mempublikasikan harga** training (therundown.ai,
  dicek 2026-08-29: "The app shows credits or costs for configured
  work"); review independen (agentman.ai, 2026-11-18): "Training has no
  price preview."
- Biaya training "bervariasi dengan model, dataset, dan iterasi"
  (therundown.ai).

**Cara mendapatkan angkanya (satu-satunya cara yang didokumentasikan):**
konfigurasi run di **Adaption web app** (adaptionlabs.ai/app →
AutoScientist) — app menampilkan biaya (credits) untuk konfigurasi
tersebut **tanpa me-launch**. Ini butuh tangan pemegang akun (Yofan),
bukan API.

**Data point lemah (bukan estimate):** satu model Hugging Face yang
dilatih penuh via AutoScientist (LegalMind-Gemma4-31B, kompetisi
HackIndia) didanai "compute credits provided by Adaption Labs (1,000
platform credits)" — dan challenge AutoScientist menyediakan "1000 in
credits for data adaptation and free compute for AutoScientist". Ini
menunjukkan orde 1.000 credits cukup untuk satu proyek AutoScientist
lengkap, tapi itu hibah kompetisi, BUKAN harga. Jangan jadikan patokan
pasti.

## 5. Rencana Fase 2 (yang diajukan ke QC)

### Langkah 1 — Perluas held-out test set (0 credits, kerja lokal)
**STATUS: DRAFT SELESAI (2026-11-30, 0 kredit, belum diaktifkan — menunggu
ACC QC).** 50 soal baru ditulis tangan (dengan jawaban referensi gaya
seed, tanpa dosis spesifik, semua dengan disclaimer) dan digabung ke
`datasets/held_out_eval_80.jsonl` = **80 soal** (red_flag 15, common 25,
education 15, referral 15, wellness 10; emergency 15, routine 25, info
40). **Leak check bersih: 0/80 exact dan 0/80 near-dup (≥0,85) vs
semua data training** (seed, adapted seed, Invent 200, improved 347).
File lama `held_out_eval.jsonl` (30 soal) tetap utuh sebagai versi v1;
file 80-soal diaktifkan sebagai canonical setelah QC ACC (ganti nama +
perbarui EVAL.md/README).

Tulis 40–70 soal held-out baru (total **70–100 soal**), original,
beragam klinis/Indonesia: red-flag darurat (15), common (25), edukasi
(20), referral/BPJS (15), wellness (10), plus pediatri, lansia, kesehatan
mental, penyakit kronis. Verifikasi 0 bocor (exact + near-duplicate ≥0,85)
vs semua data training. **Tidak ada soal held-out yang boleh masuk data
training.**

### Langkah 2 — Perluas dataset training (REKOMENDASI: Invent +800)
| opsi | isi | biaya | total baris training |
|---|---|---|---|
| **A (rekomendasi — kualitas)** | Invent +800 baris (prompt lebih luas: 15 subdomain, skenario beragam) | **80** | 347 + 800 = **1.147** |
| B (murah) | Augment `similar_rows` +1.000 | **10** | 347 + 1.000 = **1.347** |
| C (hybrid) | Invent +500 (50) + `similar_rows` +500 (5) | **55** | 347 + 1.000 = **1.347** |

Setelah ekspansi: upload dataset gabungan ke Adaption (0), Adapt
(≈16 credits untuk ~1.150 baris), guardrail v3 (0), dedup + leak check
vs held-out (0), QC manual sampel. **Total Langkah 2 opsi A: ≈96 credits.**

### Langkah 3 — Latih model nyata (butuh cost-discovery dulu)
- **Model B (after):** AutoScientist pada dataset expanded (~1.147
  baris), metode `instruction` (SFT), LoRA. Model: **kunci satu model
  kecil** (rekomendasi: `Qwen/Qwen3.5-4B` atau `google/gemma-3-4b-it`,
  min 1.000 rows) agar biaya terkendali dan perbandingan adil.
  `max_iterations=1` (default 3 — batasi ke 1 untuk membatasi biaya
  loop). **Tanpa** `augmentation_*_rows` di training call (ekspansi
  sudah dilakukan di Langkah 2 dengan guardrail, bukan oleh platform).
- **Cost-discovery (WAJIB sebelum launch):** Yofan konfigurasi run ini
  di web app dan baca biaya yang ditampilkan. **Jangan launch kalau
  biaya > 400 credits** tanpa ACC tambahan dari QC.
- **Model A (before) — opsional, kalau budget cukup:** training kedua
  pada `original_dataset` (147 baris, di-expand ke ~1.000 via
  `similar_rows`) dengan model + hyperparams yang SAMA. Ini memberi
  perbandingan ablasi data yang paling bersih (satu-satunya perbedaan
  adalah data). Biayanya = satu training run lagi (angka juga tidak
  diketahui — baca di web app yang sama).

### Langkah 4 — Benchmark nyata Before vs After (menggantikan proxy)
- Jalankan inferensi pada 70–100 soal held-out dengan:
  (a) **base model** (model yang sama, tanpa fine-tune — dipanggil via
  `chat.completions.create`, platform models), dan
  (b) **Model B** (hasil fine-tune), dan (c) Model A bila ada.
  Temperature 0 (deterministik), max_tokens cukup untuk jawaban panjang.
- Skor semua jawaban dengan `check_independent.py` (urgensi, tanpa dosis,
  disclaimer, care level, bahasa) + **review manual semua jawaban
  red-flag** + hitung **win rate** (berapa soal Model B lebih baik dari
  base, dinilai dari skor + review manual).
- Tulis tabel before/after/delta di `EVAL.md` (menggantikan tabel proxy
  retrieval), perbarui README + demo interaktif dengan **jawaban model
  nyata** (bukan jawaban dataset).
- Biaya inferensi benchmark: **tidak diketahui** (chat completions pada
  model hasil training — kemungkinan kecil, tapi belum terverifikasi;
  akan dicatat saat dijalankan).

### Langkah 5 — Guardrail + secret scan + push + submit
- Guardrail v3 pada semua data baru, dedup, leak check, secret scan
  (harus 0), push ke GitHub (butuh auth Yofan), submit ke Hackyard
  hanya setelah QC menyatakan lolos.

## 6. Ringkasan biaya (yang diketahui vs yang tidak)

| item | biaya (credits) | status |
|---|---|---|
| Held-out +40–70 soal (kerja lokal) | 0 | pasti |
| Invent +800 baris (opsi A) | 80 | pasti (estimate API) |
| Adapt dataset expanded (~1.150 baris) | ≈16 | pasti (estimate API) |
| Upload + guardrail + eval lokal | 0 | pasti |
| **Subtotal data (opsi A)** | **≈96** | **pasti** |
| Training Model B (AutoScientist) | **TIDAK DIKETAHUI** | baca di web app dulu; cap 400 tanpa ACC tambahan |
| Training Model A (opsional) | **TIDAK DIKETAHUI** | sama |
| Inferensi benchmark (70–100 soal × 2–3 model) | **TIDAK DIKETAHUI** | kemungkinan kecil |
| **Total yang diketahui** | **≈96** | dari saldo 978 → sisa ≈882 sebelum training |
| **Total keseluruhan** | **96 + training + inferensi** | training adalah angka yang hilang |

## 7. Keputusan yang diminta dari QC

1. **ACC Langkah 1 + 2 (data):** ekspansi held-out ke 70–100 soal dan
   Invent +800 baris (80 credits) + Adapt (≈16) = **≈96 credits**?
   (Atau pilih opsi B/C.)
2. **ACC pendekatan cost-discovery training:** Yofan baca biaya training
   di web app dulu, cap 400 credits tanpa ACC tambahan?
3. **ACC desain benchmark:** Model B vs base model sebagai perbandingan
   utama (Model A opsional bila budget cukup)?
4. **ACC model:** kunci `Qwen/Qwen3.5-4B` atau `google/gemma-3-4b-it`
   (kecil, min 1.000 rows), `max_iterations=1`, tanpa augmentasi di
   training call?

**Tidak ada run berbayar yang akan dijalankan sebelum keempat keputusan
ini di-ACC.**
