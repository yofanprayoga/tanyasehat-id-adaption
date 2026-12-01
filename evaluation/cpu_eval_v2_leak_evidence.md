# Bukti anti-bocor train / held-out — eval CPU ronde 3 (QC ronde 3, poin 2)

Sumber: `evaluation/cpu_eval_split_report.json` (script `scripts/cpu_eval_split.py`,
seed 42, threshold near-dup 0.85 difflib pada instruction ternormalisasi).

## Jumlah baris per split

| Split | Baris | Kategori | Severity |
|---|---|---|---|
| Train Before (seed) | 147 | red_flag 30, common 52, education 35, referral 20, wellness 10 | emergency 30, routine 52, info 65 |
| Train After (sampel v2, stratifikasi seed 42) | 147 | sama persis dengan seed (red_flag 30, common 52, education 35, referral 20, wellness 10) | sama persis dengan seed |
| Held-out (beku) | 80 | red_flag 15, common 25, education 15, referral 15, wellness 10 | emergency 15, routine 25, info 40 |
| Full improved v2 (bukan train set ronde ini) | 1.147 | red_flag 215, common 371, education 145, referral 298, wellness 118 | — |

Seed: **42** (split + sampling + training + generasi + bootstrap).

## Hasil cek hash / dedup

| Pasangan | Exact overlap | Near-dup (≥0.85) | Keterangan |
|---|---|---|---|
| seed (147) vs held-out (80) | 0/80 | 1/80 | baris held-out #23 (referral, "layanan fisioterapi") vs baris seed "layanan kesehatan jiwa" |
| v2 (1.147) vs held-out (80) | 0/80 | 1/80 | pasangan yang sama |
| **sampel After (147) vs held-out (80)** | **0/80** | **0/80** | **set train After BERSIH** |

Hash (sha256 dari hash per-baris, ada di cpu_eval_split_report.json):
- seed: `858ff81c…`, held-out: `48301756…`, v2: `64efae2a…`,
  sampel After: `7adfc144…`.

## Tentang 1 near-dup itu

Bukan kebocoran konten: template pertanyaan yang sama ("Di mana saya bisa
mendapatkan layanan X yang terjangkau?") dengan layanan BERBEDA (kesehatan
jiwa vs fisioterapi) dan jawaban referensi yang BERBEDA (rujukan ke layanan
yang berbeda). Koreksi atas klaim lama "0/80 near-dup" (QC ronde 1) sudah
ditulis di EVAL.md §7.

Sensitivitas: semua metrik ronde 3 dilaporkan dua versi — n=80 penuh dan
n=79 (baris #23 dikeluarkan). Kalau delta After-vs-Before berubah tanda
antara kedua versi, itu ditulis eksplisit di laporan.
