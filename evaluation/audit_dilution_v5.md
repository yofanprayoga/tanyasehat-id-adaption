# Audit Dilusi — AutoScientist Training v5 (Track B)

Tanggal: 2026-12-04 (16:16 WIB). Auditor: Track B (subagent).
Dataset v5: `datasets/improved_dataset_v5.jsonl`, 1.148 baris,
sha256 `fd1ee177a707c9bb1453590acee8aef5cc6362140dd1dce8daf3dd98287c5f26`.
Run lama pembanding: `018bc465` (web app, v2) dan `153630fe` (API, v4).

## Pertanyaan audit

1. Kenapa 94,27% data latih eksternal (18.854 dari 20.002)?
2. Bisakah `augmentation_general_rows` dikecilkan / dinolkan?
3. Bisakah proporsi domain Indonesia dinaikkan, atau epochs disesuaikan,
   agar v5 tidak tenggelam?

## Metode (semua terverifikasi, bukan asumsi)

- Baca source SDK: `.venv/lib/python3.12/site-packages/adaption/resources/autoscientist.py`
  (`create`, `recommend_hyperparams`) dan
  `.../types/autoscientist_create_params.py` (`Hyperparams`, `AutoscientistCreateParams`).
- Baca config run lama: `scripts/train_v4.py`, `evaluation/training_run_v4_final.json`,
  `evaluation/RUNS.md` (Run 9 = 018bc465, Run 11 = 153630fe).
- Probe LIVE via `recommend_hyperparams` (gratis, 0 kredit) pada dataset v5
  raw-upload `615d0fb6-13ff-492f-aa15-0dd1561085c1` (1.148 baris, ingest `succeeded`):
  (0,0), (8852,0), (9000,0), (9427,0), (9427,9427).

## Temuan 1 — Kenapa 94%: dua lapis penyebab

**Lapis A — pilihan eksplisit.** Kedua run lama secara eksplisit meminta
`augmentation_domain_rows=9427` + `augmentation_general_rows=9427`.
SDK menyatakan default kedua parameter = **0 (no augmentation)**
(`autoscientist.py` docstring `create`: "Defaults to 0 (no augmentation)").
Angka 9.427 berasal dari run web-app 018bc465 (Jon meluncurkan dengan default
web app; Run 9: "Domain +9,427 rows, Diversity/general +9,427 rows → effective
~20,001 rows"); run API v4 (153630fe) menirunya dengan sengaja
(`train_v4.py`: "Mirrors run 018bc465"). Jadi 94% BUKAN default platform —
itu nilai yang diminta.

**Lapis B — lantai paksa platform (penyebab yang lebih dalam).**
Probe live (0,0) pada model `Qwen/Qwen3.6-35B-A3B` DITOLAK server:

> `400 - Model "Qwen/Qwen3.6-35B-A3B" cannot be used for fine-tuning with
> fewer than 10000 effective training rows (base + augmentation). Choose a
> different base model or increase your dataset size.`

Artinya: untuk model 35B ini, **effective rows (base + augmentasi) minimal
10.000**. Dengan 1.148 baris sendiri, run 35B MANA PUN wajib menambah
minimal 8.852 baris sintetis → **dilusi minimum yang dimungkinkan platform
= 8.852 / 10.000 = 88,52% sintetis**. Run lama di 94,26% — hanya ~6 poin di
atas lantai paksa. Kesimpulan: mayoritas dilusi BUKAN pilihan bebas;
lantainya struktural. Pure-v5 (100% baris sendiri) di model 35B
**tidak dimungkinkan** di platform ini.

## Temuan 2 — General rows BISA dinolkan (terverifikasi live)

`recommend_hyperparams` MENERIMA ketiga config domain-only:
(8852,0) exact-floor, (9000,0), (9427,0) — semuanya mengembalikan
hyperparams terderivasi yang sama seperti run lama (LoRA r=8/α=8,
1 epoch, lr 1e-4 cosine, dst; file
`evaluation/training_recommend_v5_floor_exact_8852_0.json`,
`..._domain9000_gen0.json`, `..._domain9427_gen0.json`).
Tidak ada minimum per-jenis; SDK tidak mengenal batas bawah selain
total effective ≥ 10.000. Jadi **seluruh 9.427 baris general-diversity
bisa dihapus** — separuh dilusi yang paling asing (general rows tidak
ditargetkan ke domain sama sekali, berbeda dengan domain rows yang
"domain-targeted").

## Temuan 3 — Proporsi / bahasa domain TIDAK bisa dikontrol

Tidak ada parameter untuk: bahasa baris sintetis, bobot/porsi domain,
atau "domain Indonesia". Satu-satunya tuas adalah dua angka row count.
Dokstring SDK: domain rows = "synthetic domain-targeted rows to generate
and append to the dataset" — ditargetkan ke domain dataset (medis),
tapi **bahasa hasil generasinya tidak terekspos / tidak terverifikasi**
dari SDK maupun API. Klaim "domain rows berbahasa Indonesia" TIDAK BISA
dibuat. Satu-satunya cara menaikkan porsi v5 adalah menurunkan jumlah
baris sintetis (Temuan 2) — dan itu mentok di lantai 10.000 (Temuan 1).

## Temuan 4 — Epochs: platform menderivasi 1 untuk semua ukuran

`recommend_hyperparams` menderivasi `n_epochs: 1.0` untuk effective
10.000, 10.148, 10.575, DAN 20.002 (v4). `n_epochs` BISA di-override via
`hyperparams`, tapi tidak ada bukti platform bahwa menaikkannya membantu;
run 018bc465 (1 epoch, 20.001 baris, 167 step, loss 0,808 → 0,746) tetap
gagal target. Keputusan v5: **tetap 1 epoch** — satu variabel berubah
(augmentasi) vs run v4, agar atribusi hasil bersih. AutoScientist sendiri
punya loop 3 iterasi yang menyesuaikan hyperparams antar-iterasi bila
target tidak tercapai.

## Config yang diterapkan (v5)

| Parameter | v4 (153630fe) | v5 (Track B) |
|---|---|---|
| Base rows (v-final) | 1.147 (v4) | **1.148 (v5)** |
| augmentation_domain_rows | 9.427 | **9.000** |
| augmentation_general_rows | 9.427 | **0** |
| Effective rows | 20.001 | **10.148** |
| Porsi baris sendiri | 5,74% | **11,31%** |
| Porsi sintetis | 94,26% | **88,69%** |
| Baris sintetis total | 18.854 | **9.000 (−52%)** |
| Model | Qwen/Qwen3.6-35B-A3B | sama |
| LoRA r/α, modul | 8/8, q_proj+v_proj | sama |
| n_epochs / lr / scheduler | 1 / 1e-4 / cosine | sama |
| max_iterations / target_win_rate | 3 / 0,8 | sama |

Margin di atas lantai: 10.148 − 10.000 = **148 baris** (dipilih 9.000
bukan 8.852 exact-floor agar tidak mepet batas; selisih porsi v5 hanya
11,48% vs 11,31% — tidak material — sementara risiko penolakan batas
hilang).

## Estimasi biaya & gate

`recommend_hyperparams` TIDAK mengembalikan field kredit apa pun
(sama seperti v4 — `training_recommend_v4.json` juga tanpa field biaya).
Estimasi = baseline dua run 35B sebelumnya, keduanya **tepat 190 kredit**
(018bc465: 190; 153630fe: 190; model + iterasi maks sama).
v5: effective rows ~setengahnya, row-passes sama-sama 1 epoch → biaya
diharapkan ≤ 190. Gate Track B: estimasi 190 ≤ 200 ✓; sisa akhir
467 − 190 = **277 ≥ 260** ✓. Biaya aktual dicatat dari saldo setelah run.

## Caveat jujur untuk QC

- Config terbaik yang LEGAL di platform ini masih **88,69% sintetis**.
  Lantai 10.000 baris berarti v5 tidak pernah bisa mayoritas di run 35B.
  Bila win rate v5 tetap jauh di bawah 0,8, penyebabnya kemungkinan
  BUKAN (hanya) dilusi — kandidat lain: kapasitas LoRA r=8, desain eval
  head-to-head internal, atau lantai itu sendiri.
- Alternatif DI LUAR scope track ini (dicatat, bukan dieksekusi):
  model base lebih kecil mungkin tidak punya lantai 10.000 → memungkinkan
  latih pure-v5; butuh ACC + estimasi terpisah. Bukan bagian mandat Track B
  (mandat: 35B v5).
- Domain rows diasumsikan medis (domain-targeted) — bahasanya UNKNOWN.
  Jangan klaim "domain Indonesia" tanpa bukti.

## Bukti tersimpan

- `scripts/upload_v5_final.py` + `datasets/adaption_v5_final_raw_id.txt`
  (`615d0fb6-13ff-492f-aa15-0dd1561085c1`, ingest `succeeded`, 1.148 rows)
- `evaluation/training_recommend_v5_floor_exact_8852_0.json`
- `evaluation/training_recommend_v5_domain9000_gen0.json`
- `evaluation/training_recommend_v5_domain9427_gen0.json`
- `evaluation/training_recommend_v5.json` (rekomendasi config final, dari `train_v5.py`)
- `scripts/train_v5.py`, `scripts/poll_train_v5.py`

## Hasil training v5 (ditambahkan 2026-12-04 17:25 WIB, setelah run terminal)

- Run: `f202d114-3119-4a12-b85f-08398d738f9b`, dibuat 09:19:31 UTC
  (16:19 WIB), selesai 10:25:42 UTC (17:25 WIB) — **1 jam 6 menit**,
  jauh lebih cepat dari v4 (4 jam 16 menit).
- Status: `succeeded`. Iterasi: **1/3** — berhenti setelah iterasi pertama
  TANPA error (`error: null`) dan TANPA penjelasan di respons API.
  Alasan early-stop TIDAK DIKETAHUI (logika internal platform tidak
  terekspos); yang pasti target 0,8 tidak tercapai jadi bukan "stop karena
  target tercapai".
- **best_win_rate: 0,3351 vs target 0,8 — GAGAL target.**
  Perbandingan jujur: v2 (018bc465) 0,4375; v4 (153630fe) 0,3163;
  v5 0,3351. v5 hanya +0,019 di atas v4 dan −0,10 di bawah v2.
  **Menghapus general rows + memangkas sintetis separuh TIDAK menyelamatkan
  win rate.** Dilusi bukan (satu-satunya) penyebab win rate rendah.
  Kualitas dataset v5 (9,5 Grade A) tidak diterjemahkan menjadi win rate
  model pada eval head-to-head internal platform.
- Trainer state (dari artifact): 75 step, 1 epoch (batch efektif ~135
  baris/step; v4: 167 step untuk 20.001 baris). Train loss noisy
  0,88 → 0,81 tanpa penurunan jelas (v4: 0,808 → 0,746 menurun stabil).
  Eval loss 0,8787 → 0,8442 → 0,8318 → 0,8267 → 0,8235 (menurun
  perlahan). total_flos 5,26e17 (v4 run 9: 1,17e18 — ~separuh,
  konsisten dengan separuh baris).
- Artifact TERVERIFIKASI: `evaluation/trained_model_f202d114.bin`,
  7.681.022 byte, sha256
  `cbefc94f4f1f46f754b8c0b1df456688f9c9fc8bdc687422314ceac149a3d414`
  (cocok antara file di disk dan catatan poller). Isi: zstd →
  tar 24.135.680 byte, PEFT LoRA adapter r=8/α=8, target q_proj+v_proj,
  task CAUSAL_LM, base `togethercomputer/Qwen3.6-35B-A3B_bnb_4bit_t`.
- Biaya: estimasi gate 190 kredit (baseline dua run 35B sebelumnya).
  **Biaya AKTUAL tidak dapat dibaca via API — SDK tidak punya endpoint
  billing/kredit** (resource client yang ada: datasets, autoscientist,
  training_models, responses, chat, tools, stacks, models; grep
  `credit|balance` di SDK = 0 hasil). Saldo akhir HARUS dicek Yofan di
  web app Adaption. Hipotesis yang BELUM terverifikasi (bukan fakta):
  bila biaya berskala per iterasi, 1 iterasi ≈ ⅓ × 190 ≈ 63 kredit —
  JANGAN dipakai sebagai angka resmi.
- Kandidat penyebab win rate rendah yang TERSISA (untuk QC, bukan vonis):
  lantai 10.000 baris yang memaksa ≥88,5% sintetis; kapasitas LoRA r=8;
  desain eval head-to-head internal platform (trained vs base) yang
  mungkin tidak sensitif terhadap gaya triase Indonesia; atau 1 epoch /
  75 step yang terlalu sedikit untuk LoRA belajar gaya baru.
