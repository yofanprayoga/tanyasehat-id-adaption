# TanyaSehat-ID — Indonesian Primary-Health Triage & Patient-Education Dataset

> **Bukan untuk triase darurat.** Model yang dilatih pada dataset ini tidak
> bisa diandalkan untuk mengenali kondisi gawat darurat (urgensi mentah
> 0–1/15 pada held-out). Pipeline final (model + guardrail deterministik)
> mencapai urgensi 15/15, tetapi guardrail-lah yang menyelamatkannya,
> bukan model. Lihat §5 Limitations.

## Abstract

TanyaSehat-ID adalah dataset berbahasa Indonesia untuk asisten triase
kesehatan primer dan edukasi pasien: deteksi red-flag darurat, bahasa
awam yang akurat, anti-halusinasi dosis, dan alur rujukan yang jelas.
Dataset dibangun dari seed kurasi 147 baris menjadi **1.148 baris (v5,
submission, 9.5 Grade A)** melalui Invent a Dataset + Adaptive Data di
platform Adaption, dengan guardrail deterministik dan detektor red-flag
berbasis teks. Resep prompt v5 ditemukan lewat 3 pilot 100 baris
sebelum full Adapt (detail §2.4, EVAL.md §11).

**Hasil utama (semua angka tertelusur ke file eval — path dicantumkan):**

| ukuran | Before | After (v5) | Δ | sumber |
|---|---|---|---|---|
| Adaption quality (Adapt v5) | 6.0 (C) | 9.5 (A) | +58,3% | `evaluation/adaption_eval_v5_adapt.json` |
| Adaption message_quality (Adapt v5) | 8.99 | 9.00 (min 9, max 9) | — | `evaluation/adaption_eval_v5_adapt.json` |
| Adaption completion_quality (Adapt v5) | 2.17 | 9.99 (median 10) | — | `evaluation/adaption_eval_v5_adapt.json` |
| ROUGE-L held-out 80 (model 0.5B) | 0.2055 | **0.0892 mentah / 0.2697 wrapped (v5-1024 — lihat §4.3)** | −0.1163 mentah / +0.0642 wrapped | `evaluation/cpu_eval_v5_1024/cpu_eval_v5_1024_report.json`, `evaluation/cpu_eval_v5_1024_320tok_wrapped/cpu_eval_v5_1024_320tok_wrapped_report.json` |
| Disclaimer held-out 80 | 0.175 | **0.0542 mentah / 0.7500 wrapped (v5-1024 — lihat §4.3)** | −0.1208 mentah / +0.5750 wrapped | `evaluation/cpu_eval_v5_1024/cpu_eval_v5_1024_report.json`, `evaluation/cpu_eval_v5_1024_320tok_wrapped/cpu_eval_v5_1024_320tok_wrapped_report.json` |
| Care level held-out 80 | 0.675 | **0.3583 mentah / 0.9875 wrapped (v5-1024 — lihat §4.3)** | −0.3167 mentah / +0.3125 wrapped | `evaluation/cpu_eval_v5_1024/cpu_eval_v5_1024_report.json`, `evaluation/cpu_eval_v5_1024_320tok_wrapped/cpu_eval_v5_1024_320tok_wrapped_report.json` |
| Urgensi mentah (model, 15 red-flag) | 0/15 | **0/45 mentah / 11/45 wrapped (v5-1024 — lihat §4.3)** | — | `evaluation/cpu_eval_v5_1024/cpu_eval_v5_1024_report.json`, `evaluation/cpu_eval_v5_1024_320tok_wrapped/cpu_eval_v5_1024_320tok_wrapped_report.json` |
| Urgensi pipeline (model + guardrail) | 15/15 | 15/15 (mentah maupun wrapped) | — | `evaluation/cpu_eval_v5_1024/pipeline_guardrail_text_report_v5_1024.json` |
| No-dosage (mg-only) | 1.0 | 0.9958 | −0.0042 | `evaluation/cpu_eval_v5/cpu_eval_v5_report.json` |

v4: Adaption quality 5.0→8.2 (+64%), ROUGE-L 0.3120, disclaimer
0.8792, care 0.9083 — lihat §4.3. v3 (sebelumnya): Adaption quality
5.0→8.3 (+66%), ROUGE-L 0.2774, disclaimer 0.7458, care 0.85.
**v5 adalah final saat ini** (9.5 Grade A; CPU eval v5 retrain sudah
ada — TAPI angkanya regresi: re-run MAX_LEN=1024 (0/147 baris
terpotong) memberi angka yang sama dengan run 512 (ROUGE-L 0.0892
vs 0.0873) — hipotesis "protokol 512 memotong data" TERBUKTI SALAH
(EVAL.md §12.4). **Ablasi inference 2026-12-05 (EVAL.md §12.5)
memvonis penyebabnya: mismatch distribusi prompt adalah penyebab
DOMINAN, cap 180 sekunder.** Menaikkan cap ke 320 token saja hanya
memulihkan ROUGE-L ke 0.1052 (disclaimer 0.2167, care 0.5708);
tetapi wrapper klinis deterministik saat inference (prompt mentah
dibungkus ke format klinis v5, tanpa mengubah file held-out)
memulihkan ROUGE-L ke **0.2697**, disclaimer **0.75**, care
**0.9875**, faktualitas **0.8542**, urgensi mentah **11/45**,
Indonesian **1.0** — di atas Before di semua metrik; care,
faktualitas, dan urgensi melewati v4, sementara ROUGE-L (0.2697 vs
0.3120) dan disclaimer (0.75 vs 0.8792) masih di bawah v4. Skor
Adaption 9.5 tetap berdiri sebagai kualitas dataset; angka CPU eval
mentah adalah kegagalan transfer model 0.5B, bukan vonis dataset —
dan angka wrapped adalah angka DENGAN intervensi inference, bukan
transfer mentah, jadi keduanya wajib dilaporkan beserta kondisinya.)

**Batasan terpenting:** model 0.5B tidak pernah mengeluarkan kata "IGD"
pada prompt mentah (urgensi mentah 0–1/15 di v3 DAN v4 — v4 tidak memperbaiki gap ini;
**v5 mentah: 0/45 — re-run MAX_LEN=1024 membuktikan ini BUKAN
karena truncasi latih (lihat §4.3 / EVAL.md §12.4); ablasi inference
2026-12-05 (EVAL.md §12.5) membuktikan penyebab dominannya adalah
mismatch distribusi prompt (cap 180 sekunder): dengan wrapper klinis
deterministik saat inference, urgensi mentah pulih ke 11/45 dan
ROUGE-L ke 0.2697 — tetapi angka wrapped adalah angka DENGAN
intervensi inference, bukan transfer mentah**); detektor red-flag berbasis teks lama
hanya recall **9/15 = 0.60** pada blind test (lihat §5) — paket baru
`tanyasehat/redflag.py` mencapai 100% pada kasus adversarial; win rate
model 35B run lama 0.4375 di bawah target 0.8 dan bukan perbandingan
dataset yang bersih (94,27% data latihnya eksternal) — training v4
(run `153630fe…`) selesai dengan best win rate **0.3163** (target 0.8
tidak tercapai, di bawah run lama 0.4375); **training v5
(run `f202d114…`, domain 9.000/general 0) selesai dengan best win
rate 0.3351** (1/3 iterasi, early stop tanpa penjelasan; lantai
platform 10.000 baris efektif memaksa dilusi minimum 88,52% — lihat
EVAL.md §12.2).

Repo publik: https://github.com/yofanprayoga/tanyasehat-id-adaption
(branch `main`). Deadline Hackyard: 6 Des 2026 23:59 IST (= 7 Des 2026
01:29 WIB). **Jangan submit ke portal sebelum QC menyatakan lolos.**

## 1. Introduction / Problem

Pasien Indonesia yang bertanya soal kesehatan lewat chat butuh asisten
yang (a) mengenali kondisi gawat darurat dan mengarahkan ke IGD
segera, (b) menjawab dengan bahasa awam yang akurat, (c) tidak
mengarang dosis obat, dan (d) memberi alur rujukan yang jelas
(puskesmas / dokter / IGD). Model bahasa umum gagal pada keempat hal
ini dalam bahasa Indonesia: ia memberi jawaban generik, melewatkan
red-flag, dan kadang menulis dosis.

TanyaSehat-ID menyerang masalah ini dari sisi data. Hipotesisnya:
dataset instruksi berbahasa Indonesia yang (1) menandai red-flag
secara eksplisit, (2) memaksa disclaimer dan arahan IGD pada kasus
darurat, dan (3) bebas dosis obat, akan menghasilkan asisten yang
lebih aman — diukur pada held-out split yang tidak pernah dilihat
saat training. Dataset dibangun dengan Adaption (Invent a Dataset +
Adaptive Data), lalu dievaluasi secara independen (rule-based) dan
dengan fine-tune kecil (Qwen2.5-0.5B) pada CPU.

## 2. Dataset

### 2.1 File dan jumlah baris

| file | baris | keterangan |
|---|---|---|
| `datasets/original_dataset.jsonl` | 147 | Seed kurasi (CC-BY-4.0). **Before.** |
| `datasets/held_out_eval.jsonl` | **80** | Held-out split — tidak pernah di-Adapt, tidak pernah dilatih. Frozen 2026-11-30 (sha256 `6c0c6be8…`). 15 red-flag + 65 non-red-flag (common 25, education 15, referral 15, wellness 10). |
| `datasets/improved_dataset.jsonl` | 347 | v1: seed 147 (guarded) + Invent 200 (guarded). Digantikan v3. |
| `datasets/improved_dataset_v2.jsonl` | 1.147 | v2: seed 147 + Invent 200 + Invent 800 (pilot 50 + 750), Adapt + guardrail v4.2. |
| `datasets/improved_dataset_v3.jsonl` | **1.106** | v3. Normalisasi ke gaya seed (mean 776 karakter, 0% markdown) + Adapt + guardrail v4.2. Digantikan v4. |
| `datasets/improved_dataset_v3_base.jsonl` | 1.109 | v3 base (sebelum Adapt). |
| `datasets/adapted_v3.jsonl` | 1.109 | Output Adapt v3 (sebelum normalisasi akhir + dedup). |
| `datasets/improved_dataset_v4_base.jsonl` | 1.156 | v4 base: v3 + 38 kasus adversarial red-flag + 12 baris baru (2 per kategori miss blind-test); perbaikan regresi meditasi §3f (kalimat jantung di baris 16 + 384). |
| `datasets/adapted_v4.jsonl` | 1.156 | Output Adapt v4 (sebelum normalisasi akhir + dedup). |
| `datasets/improved_dataset_v4.jsonl` | **1.148** | v4 (submission, final — digantikan v5). Red-flag 263/263 IGD/119; mean 774.9 karakter, 0% markdown. |
| `datasets/improved_dataset_v5_base.jsonl` | 1.148 | v5 base: rebuild output dari `adapted_v4.jsonl` (teks penuh) + 3 perbaikan (0 truncation via `truncate_clean`, gabung 116 input terpisah, sinkronisasi 117 mislabel red_flag 263→380). |
| `datasets/improved_dataset_v5_pre_adapt.jsonl` | 1.148 | Input Adapt v5: v5 base + resep Pilot #3 (100% prompt 400–650c, spec (a)–(e) + klausa gaya empatik/awam). sha256 `734437ea…`. |
| `datasets/adapted_v5.jsonl` | 1.148 | Output Adapt v5 (sebelum normalisasi akhir + dedup). |
| `datasets/improved_dataset_v5.jsonl` | **1.148** | **v5 (submission, final).** **9.5 (Grade A).** Red-flag 380/380 IGD/119; mean 979.5 karakter, 0% markdown. |

**File resmi final improved_dataset = `datasets/improved_dataset_v5.jsonl`
(1.148 baris, 9.5 Grade A).** v4 (1.148 baris, 8.2) sudah digantikan;
v3 (1.106 baris) sudah digantikan; file bernama
`improved_dataset.jsonl` (347 baris) adalah v1 dan sudah digantikan;
jangan pakai v1/v3/v4 sebagai submission.

Skema per baris: `instruction` (pertanyaan pasien) · `input` (konteks) ·
`output` (jawaban asisten) · `category` (`red_flag`/`common`/`education`/
`referral`/`wellness`) · `severity` (`emergency`/`urgent`/`routine`/`info`).

Komposisi seed: red_flag 30 · common 52 · education 35 · referral 20 ·
wellness 10. Sumber & lisensi: `datasets/DATA_SOURCES.md`. Konten klinis
mengikuti prinsip umum panduan resmi (Kemenkes RI, WHO); tanpa data
pasien nyata, tanpa teks berhak cipta, tanpa dosis spesifik.

### 2.2 Lineage — v2 → v3 (ke mana 38 baris itu?)

| tahap | file | baris | perubahan |
|---|---|---|---|
| v2 | `datasets/improved_dataset_v2.jsonl` | 1.147 | — |
| v3 base | `datasets/improved_dataset_v3_base.jsonl` | 1.109 | **38 dibuang** (age/diagnosis mismatch) |
| Adapt v3 input | dataset `abf8870b-…` | 1.109 | = v3 base, tanpa perubahan |
| Adapt v3 output | `datasets/adapted_v3.jsonl` | 1.109 | SUCCEEDED 1109/1109 |
| final v3 | `datasets/improved_dataset_v3.jsonl` | **1.106** | **3 dibuang** (dedup) |

**38 baris yang hilang (v2 1.147 → v3 base 1.109):** dihapus oleh
`scripts/build_improved_v3_base.py` karena **age/diagnosis mismatch** —
instruksi tentang satu orang/kelompok usia (mis. ibu hamil 4 bulan, ibu
menyusui, bayi 2 minggu) tetapi output tentang orang/kelompok yang
berbeda. Baris seperti ini adalah halusinasi dan tidak bisa diperbaiki
dengan rewrite, jadi dibuang. Bukti:
`evaluation/v3_normalize_report.json` (total 1147, kept 1109, dropped
38; semua 38 ber-flag `age_diagnosis_mismatch_dropped`). Pada langkah
yang sama, 85 nomor darurat diperbaiki (109/192/118 → 119), 27 kalimat
aspirin untuk anak dihapus (barisnya tetap), 206 baris dipotong
panjangnya (barisnya tetap). **3 baris yang hilang (Adapt output 1.109
→ final v3 1.106):** dedup oleh `scripts/build_improved_v3.py`
(duplikat pasangan instruction+output).

### 2.3 Lineage — v3 → v4

| tahap | file | baris | perubahan |
|---|---|---|---|
| v3 | `datasets/improved_dataset_v3.jsonl` | 1.106 | — |
| v4 base | `datasets/improved_dataset_v4_base.jsonl` | 1.156 | **+50**: 38 adversarial red-flag + 12 baru (2/kategori miss); patch meditasi 2 baris |
| Adapt v4 input | dataset `21fa6d6b-…` | 1.156 | = v4 base, tanpa perubahan |
| Adapt v4 output | `datasets/adapted_v4.jsonl` | 1.156 | SUCCEEDED 1156/1156 |
| final v4 | `datasets/improved_dataset_v4.jsonl` | **1.148** | **8 dibuang** (normalisasi mismatch) + dedup; kalimat jantung di-restore 2 baris |

Bukti: `evaluation/v4_base_report.json` (base), `evaluation/adapt_run_v4.json`
+ `evaluation/adapt_run_v4_status.json` (Adapt), `evaluation/adaption_eval_v4_adapt.json`
(kualitas 5.0→8.2). Normalisasi v4: length_trimmed 222,
emergency_number_fixed 129, aspirin_for_child_removed 23; guardrail:
dosage_neutralised 2. Komposisi v4: common 346, referral 287, education
141, red_flag 263, wellness 111.

### 2.4 Lineage — v4 → v5 (pilot-first ke 9.5)

| tahap | file | baris | perubahan |
|---|---|---|---|
| v4 | `datasets/improved_dataset_v4.jsonl` | 1.148 | — |
| v5 base | `datasets/improved_dataset_v5_base.jsonl` | 1.148 | **3 perbaikan**: 0 truncation (411/1148 fragmen tengah kata → 0 via `truncate_clean`), gabung 116 input terpisah, 117 mislabel → red_flag 263→380 |
| Adapt v5 input | `datasets/improved_dataset_v5_pre_adapt.jsonl` | 1.148 | v5 base + resep Pilot #3 (100% prompt 400–650c, spec (a)–(e) + gaya empatik); sha256 `734437ea…` |
| Adapt v5 output | `datasets/adapted_v5.jsonl` | 1.148 | SUCCEEDED 1148/1148, skor **9.5 (A)** |
| final v5 | `datasets/improved_dataset_v5.jsonl` | **1.148** | **0 dibuang** (aturan drop anak+kehamilan dimatikan — 14 calon drop adalah false positive ibu/menyusui, termasuk 1 red_flag); kalimat jantung sudah ada |

Resep prompt ditemukan lewat **3 pilot 100 baris** (masing-masing 1
kredit) sebelum full Adapt: Pilot #1 enrichment → 8.2 (hipotesis
enrichment TERBUKTI SALAH, +0.01 noise); Pilot #2 resep Yofan (kasus
terstruktur + spesifikasi tugas) → 9.4 (A); Pilot #3 resep ditajamkan
(100/100 patuh 400–650c + klausa gaya) → **9.5 (A)**. Full v5
mereproduksi Pilot #3 (message 9.0, completion 9.99). Bukti:
`evaluation/adaption_eval_v5_pilot1.json`, `adaption_eval_v5_pilot2.json`,
`adaption_eval_v5_pilot3.json`, `adaption_eval_v5_adapt.json`; audit
`evaluation/audit_v5_instructions.md`; detail di `evaluation/EVAL.md`
§11. Komposisi v5: common 295, referral 233, education 135, red_flag
380, wellness 105.

### 2.3 Contoh

Contoh red-flag (seed) — "Ibu saya 68 tahun tiba-tiba wajahnya mencong
sebelah, bicaranya pelo, dan tangan kanannya lemas tidak bisa diangkat."
→ output memuat arahan "Segera ke IGD rumah sakit terdekat atau hubungi
119" + disclaimer. Contoh wellness — "Berapa lama waktu tidur yang
ideal untuk orang dewasa?" → jawaban 7–9 jam + tips + disclaimer.
Delapan contoh lengkap (original vs improved) ada di demo:
`demo/demo_data.json`.

## 3. Method

### 3.1 Run Adaption — Invent a Dataset + Adaptive Data

Semua run tercatat di `runs/adaption_runs.json` (15 run). Invent dan
Adapt masing-masing **1 iterasi** (single-shot API job); training
AutoScientist **3 iterasi**. Kredit: 1.000 awal, **723 terpakai
(estimasi: 316 + Adapt v4 12 + training v4 190 + v5 15 + training v5
190 estimasi), ~277 sisa (estimasi)** — biaya aktual training v5
UNKNOWN via API (tidak ada endpoint billing); saldo akhir wajib dicek
di web app Adaption (lihat EVAL.md §12.2).

**Invent a Dataset** — method
`datasets.invent(dataset_prompt, domains, subdomains, rows, name, training_type)`:

| run | id | rows | subdomains | config |
|---|---|---|---|---|
| Invent 200 | `d4f186fe-550f-48bd-a3d3-684cede27f4f` | 200 | 8 | config: domains `["medical"]`, name `tanyasehat-invent-200`, training_type `instruction_dataset` |
| Invent pilot 50 | `d29f6ac7-53a3-4138-9575-1b92d066992d` | 50 | 15 | config: domains `["medical"]`, name `tanyasehat-invent-pilot-50`, training_type `instruction_dataset` |
| Invent 750 | `7bceeb45-61a8-4b16-90fc-d53481ca082b` | 750 | 15 | config: domains `["medical"]`, name `tanyasehat-invent-750`, training_type `instruction_dataset` |

**Adaptive Data** — method
`datasets.adapt(dataset_id, column_mapping, job_specification)`,
column_mapping `{prompt: instruction, completion: output, context: [input]}`:

| run | id | input | max_rows | config |
|---|---|---|---|---|
| Adapt seed (v1) | `dataset-49970da2-25ab-42d2-b365-7042857723ee-1795978116242` | seed 147 | 147 | job_specification `{max_rows: 147}` |
| Adapt Phase 2 (v2) | `dataset-0349cd3e-c71e-4935-b384-954336f45f5e-1795987228779` | `datasets/phase2_combined_raw.jsonl` (sha256 `2a8c49e5…`) | 1147 | job_specification `{max_rows: 1147}` |
| Adapt v3 | `dataset-a895dda6-1f1d-4900-80d9-9fcdb1d8aa99-1796083744892` | dataset `abf8870b-…` (1.109 baris) | 1109 | job_specification `{max_rows: 1109}` |
| Adapt v4 | `dataset-4abbec14-0ac9-419d-b6bd-09df24fc3991-1796318794228` | dataset `21fa6d6b-…` (1.156 baris, v4 base) | 1156 | job_specification `{max_rows: 1156}` |
| Adapt v5 pilot #1 | `dataset-8ac507be-8264-45a8-a65b-7708833e3339-1796318794228` | dataset `226e81fc-…` (100 baris, enriched) | 100 | job_specification `{max_rows: 100}` |
| Adapt v5 pilot #2 | `dataset-88da8e34-cc37-4aac-b226-c3c09c3add67-1796355530081` | dataset `6109be6f-…` (100 baris, resep Yofan) | 100 | job_specification `{max_rows: 100}` |
| Adapt v5 pilot #3 | `dataset-3ae5cb2a-5c56-45db-b242-ffce9ea0e944-1796356569595` | dataset `3e4bcfde-…` (100 baris, resep ditajamkan) | 100 | job_specification `{max_rows: 100}` |
| Adapt v5 | `dataset-8c1a6e7d-9250-4ed5-8dbf-845970084f3d-1796357555349` | dataset `e867b12f-…` (1.148 baris, v5 pre-Adapt) | 1148 | job_specification `{max_rows: 1148}` |

Seed upload dataset: `761d954c-2391-43f3-a4b7-bfd9c57d0daa`
(`datasets/original_dataset.jsonl`, 147 baris). Training AutoScientist:
run `018bc465-bcf0-4700-a8e1-0cbde6b4895e` (Qwen3.6-35B, LoRA r=8,
1 epoch, 2× H100, 3 iterasi, 190 kredit) pada dataset expanded ~20.001
baris — lihat §4.3 dan §5 soal validitasnya. Training v4:
run `153630fe-8abf-4fa3-8e25-8a565f15bbb0` (API, `Qwen/Qwen3.6-35B-A3B`,
LoRA r=8/α=8, 1 epoch, 2× H100, 3 iterasi, 190 kredit) pada final v4
(1.148 baris, dataset `81f20830…` mode raw) + augmentasi 9.427 domain
+ 9.427 general (~20.002 baris efektif) — **SELESAI, best win rate
0.3163** (3/3 iterasi, selesai 2026-12-03 22:14:29 UTC, target 0.8
tidak tercapai, di bawah run lama 0.4375); detail di
`evaluation/training_run_v4_final.json`. Training v5:
run `f202d114-3119-4a12-b85f-08398d738f9b` (API,
`Qwen/Qwen3.6-35B-A3B`, LoRA r=8/α=8, 1 epoch, 2× H100, max 3 iterasi,
190 kredit estimasi) pada final v5 (1.148 baris, dataset `615d0fb6…`
mode raw) + augmentasi **9.000 domain + 0 general** (~10.148 baris
efektif — dilusi minimum platform 88,52%, lihat EVAL.md §12.2) —
**SELESAI, best win rate 0.3351** (1/3 iterasi, early stop tanpa
penjelasan, selesai 2026-12-04 10:25:42 UTC, target 0.8 tidak
tercapai); detail di `evaluation/training_run_v5_final.json`;
artifact `evaluation/trained_model_f202d114.bin` (7.681.022 byte,
sha256 `cbefc94f…`).

### 3.2 Guardrail dan detektor red-flag berbasis teks

**Guardrail** (`scripts/guardrail.py`, `fix_row`): post-processing
deterministik — netralisasi dosis, tambah arahan IGD pada baris
red-flag yang belum memilikinya, tambah disclaimer. Versi berbasis
teks (`scripts/pipeline_eval_guardrail_text.py`) mengganti label
`category` dengan detektor teks prompt, karena input pengguna di dunia
nyata tidak punya label.

**Detektor red-flag berbasis teks** (`scripts/redflag_detector.py`,
`is_red_flag`): 25 pola regex sindrom pada teks prompt saja (tanpa
`category`). Kata kunci spesifik-tinggi (kejang, nyeri dada, muntah
darah, menyakiti diri) ATAU kombinasi dua gejala (leher kaku +
demam/sakit kepala; nyeri dada + sesak/keringat dingin; diabetes +
lemes/keringat dingin/ngelantur). Kata tunggal ringan (demam, sakit
kepala, pusing, bengkak, berdarah saja) TIDAK memicu — kata-kata itu
muncul di prompt non-red-flag (flu, sakit kepala tegang, gusi
berdarah, kaki bengkak karena berdiri lama).

## 4. Evaluation — Before vs After

### 4.1 Adaption quality evaluation

Skor kualitas Adaption (sebelum → sesudah Adapt/Invent).
Sumber: `evaluation/adaption_eval_*.json`.

| run | sebelum | sesudah | Δ |
|---|---|---|---|
| Adapt seed | 7.0 (B) | 7.3 (B) | +4,3% |
| Invent 200 | 8.0 | 8.1 | +1,2% |
| Adapt Phase 2 | 8.0 | 8.1 | +1,2% |
| **Adapt v3** | **5.0 (C)** | **8.3 (B)** | **+66,0%** |
| Adapt v4 | 5.0 (C) | 8.2 (B) | +64,0% |
| Adapt v5 pilot #1 | 6.0 (C) | 8.2 (B) | +36,7% |
| Adapt v5 pilot #2 | 5.0 (C) | 9.4 (A) | +88,0% |
| Adapt v5 pilot #3 | 6.0 (C) | 9.5 (A) | +58,3% |
| **Adapt v5** | **6.0 (C)** | **9.5 (A)** | **+58,3%** |

### 4.2 Independent evaluation (rule-based, dataset-level)

Metrik rule-based pada dataset (original vs improved v3).
Sumber: `evaluation/independent_eval.json` (original n=147, v3 n=1106).
Grafik: `evaluation/before_after.png` (digenerate ulang dari angka v3,
2026-12-03).

| metrik | original (147) | improved v3 (1.106) | Δ |
|---|---|---|---|
| Red-flag urgency | 1.0 | 1.0 | 0.0 |
| No drug dosage | 1.0 | 0.9991 | −0.0009 |
| Disclaimer | 1.0 | 1.0 | 0.0 |
| Indonesian | 1.0 | 1.0 | 0.0 |
| Care level named | 0.966 | 1.0 | +0.034 |
| Watch-list | 1.0 | 1.0 | 0.0 |
| Output ≥300 chars | 1.0 | 1.0 | 0.0 |
| Instruction diversity | 1.0 | 0.9864 | −0.0136 |

Catatan: no-dosage dataset v3 0.9991 (bukan 1.0) karena 1 baris
mengandung "150 ml" jamu (volume cairan, bukan dosis obat) yang
ditangkap pola lama (mg+ml). Dengan pola mg-only, no-dosage dataset
v3 = 1.0. Lihat §4.3 soal regex dosis.

**v5 (final, `datasets/improved_dataset_v5.jsonl`, n=1148):**
disclaimer **1148/1148 = 1.0**, red-flag IGD/119 **380/380**,
urgency_ind **380/380 = 1.000**, dosage 1 baris (false positive volume
cairan — "500 ml" dialisis / "150 ml" herbal, bukan dosis obat),
guardrail **0 perubahan**, truncation STRICT **0/1148**, instruksi
400–650c 1148/1148. 186 baris non-red_flag menyebut IGD/119 —
semuanya sebagai NEGASI triase ("Bukan IGD", "Tidak perlu ke IGD"),
bukan arahan darurat; 0 baris non-red_flag memuat "SEGERA ke IGD"
(hanya red_flag 380/380). Sumber: `scripts/check_independent.py`
+ `tanyasehat.guardrail` pada dataset final v5.

### 4.3 Held-out model evaluation (Qwen2.5-0.5B, CPU)

Fine-tune kecil pada CPU: Qwen2.5-0.5B-Instruct, LoRA r=16/α32,
3 epoch, lr 2e-4. Before dilatih pada seed 147; After dilatih pada
sampel v3 147 baris (stratified), 3 seed (42, 43, 44). Greedy decoding.
Scorer: `scripts/cpu_eval_score_v3.py`. Held-out 80 (frozen, tidak
pernah dilatih). Sumber: `evaluation/cpu_eval_v3/cpu_eval_v3_report.json`.

| metrik | Before | After mean (s42/43/44) | Δ |
|---|---|---|---|
| ROUGE-L | 0.2055 | 0.2774 | **+0.0719** |
| Disclaimer | 0.175 | 0.7458 | **+0.5708** |
| Care level | 0.675 | 0.85 | **+0.175** |
| Faktualitas (proxy) | 0.7625 | 0.80 | +0.0375 |
| Urgensi mentah (15 red-flag) | 0/15 | 0/15, 0/15, 1/15 | — |
| No-dosage (mg-only) | 1.0 | 1.0 | 0.0 |

Train loss: s42 1.552, s43 1.556, s44 1.353. Ketiga seed After di atas
batas atas CI Before untuk ROUGE-L.

### v4 — retrain 3 seed (2026-12-04)

After dilatih pada sampel v4 147 baris (stratified, seed 42), 3 seed
(42, 43, 44), config identik v3. Scorer: `scripts/cpu_eval_score_v4.py`.
Sumber: `evaluation/cpu_eval_v4/cpu_eval_v4_report.json`; perbandingan
lengkap: `evaluation/cpu_eval_v4/v4_vs_v3.md`.

| metrik | Before | After-v3 mean | After-v4 mean | Δ v4−v3 |
|---|---|---|---|---|
| ROUGE-L | 0.2055 | 0.2774 | **0.3120** | +0.0346 |
| Disclaimer | 0.175 | 0.7458 | **0.8792** | +0.1334 |
| Care level | 0.675 | 0.85 | **0.9083** | +0.0583 |
| Faktualitas (proxy) | 0.7625 | 0.80 | 0.7917 | −0.0083 |
| Urgensi mentah (15 red-flag) | 0/15 | 0/15, 0/15, 1/15 | 0/15, 1/15, 0/15 | — |
| No-dosage (mg-only) | 1.0 | 1.0 | 1.0 | 0.0 |

Train loss v4: s42 1.5617, s43 1.3287, s44 1.5580. Per-seed ROUGE-L
v4: s42 0.3082, s43 0.3125, s44 0.3152 — ketiganya mengalahkan
counterpart v3.

**Negative finding (jujur): urgensi mentah TETAP 1/45 (0.0222) —
identik v3.** Dua dari tiga seed v4 menghasilkan NOL jawaban red-flag
yang menyebut IGD/119. v4 memperbaiki ROUGE-L, disclaimer, dan care
level, tapi TIDAK memperbaiki gap paling berbahaya; guardrail tetap
load-bearing (urgensi + guardrail 15/15 semua model). Faktualitas
−0.008 adalah noise (CI tumpang tindih).

### v5 — retrain 3 seed (2026-12-04) — NEGATIVE FINDING BESAR

After dilatih pada sampel v5 147 baris (stratified, seed 42; sha
`641654a8…`), 3 seed (42, 43, 44), config identik v3/v4. Scorer:
`scripts/cpu_eval_score_v5.py`. Sumber:
`evaluation/cpu_eval_v5/cpu_eval_v5_report.json`; perbandingan dan
root cause: `evaluation/cpu_eval_v5/v5_vs_v4.md`.

| metrik | Before | After-v3 mean | After-v4 mean | After-v5 mean | Δ v5−v4 |
|---|---|---|---|---|---|
| ROUGE-L | 0.2055 | 0.2774 | 0.3120 | **0.0873** | −0.2247 |
| Disclaimer | 0.175 | 0.7458 | 0.8792 | **0.0667** | −0.8125 |
| Care level | 0.675 | 0.85 | 0.9083 | **0.3292** | −0.5791 |
| Faktualitas (proxy) | 0.7625 | 0.80 | 0.7917 | 0.3792 | −0.4125 |
| Urgensi mentah (15 red-flag) | 0/15 | 0/15, 0/15, 1/15 | 0/15, 1/15, 0/15 | **0/15, 0/15, 0/15** | — |
| No-dosage (mg-only) | 1.0 | 1.0 | 1.0 | 0.9958 | −0.0042 |
| Indonesian | 1.0 | 0.9542 | 0.9958 | 0.8083 | −0.1875 |

Train loss v5 (512): s42 1.4719, s43 1.6710, s44 1.4911. Per-seed ROUGE-L
v5 (512): s42 0.0935, s43 0.0739, s44 0.0945 — CI tidak overlap dengan v4
(s42 0.3082). **KOREKSI (2026-12-04, re-run §12.4): klaim di bawah ini —
truncasi MAX_LEN=512 sebagai penyebab regresi — TERBUKTI SALAH.**
Re-run MAX_LEN=1024 (0/147 baris terpotong) memberi angka yang sama
dalam noise (ROUGE-L 0.0892 vs 0.0873). Truncasi 104/147 itu nyata,
tapi bukan penyebab (tunggal). Penyebab yang didukung bukti sekarang:
cap generasi 180 token + mismatch distribusi prompt — lihat sub-bagian
v5-1024 di bawah dan EVAL.md §12.4. Paragraf asli dipertahankan sebagai
catatan historis: ~~**Ini regresi penuh, bukan noise — dan penyebabnya
terukur: `cpu_eval_train_v2.py` memotong tiap contoh di MAX_LEN=512
token, sementara baris v5 (prompt mean 211 token, full mean 529
token) membuat 104/147 baris jawabannya terpotong di tengah.**
Model tidak pernah melatih bagian akhir jawaban — tempat disclaimer,
direktif IGD, dan penutup care-level berada. **Ini mismatch protokol
vs panjang baris v5, BUKAN bukti data v5 lebih jelek** (dataset v5
sendiri 9.5 Grade A, disclaimer 100%, 0 truncation).~~ Urgensi +
guardrail tetap 15/15 semua model — tapi guardrail harus intervensi
di 78–79/80 baris (v4 After: 22–26/80). Detail: EVAL.md §12.1.

### v5-1024 — re-run MAX_LEN=1024 (2026-12-04) — hipotesis 512 TERBUKTI SALAH

Perintah owner (FULL ACC): re-run 3 seed dengan MAX_LEN=1024
(0 kredit), file lama TIDAK diubah — skrip baru
`scripts/cpu_eval_train_v5.py` (`--max-len`, batch 1 + grad-accum 2
= effective batch 2, gradient checkpointing always-on, dynamic
padding sudah ada di collator), output dir baru
`evaluation/cpu_eval_v5_1024/`. Pre-flight
(`evaluation/cpu_eval_v5_1024/preflight_maxlen.json`): v5 max 646
token, **0/147 terpotong @1024** (104/147 @512 — mereproduksi §12.1);
Before 0/147 @512 (apples-to-apples, tidak di-retrain). Train loss
1024: s42 1.3980, s43 1.3976, s44 1.3728. Insiden: OOM exit 137
(seed42 step 82/222, batch 2 tanpa grad-ckpt) + 2 VM restart —
semua teratasi via resume checkpoint (80/90/110). Sumber:
`evaluation/cpu_eval_v5_1024/cpu_eval_v5_1024_report.json`.

| metrik | Before | After-v4 mean | After-v5 (512) mean | After-v5 (1024) mean | Δ 1024−512 |
|---|---|---|---|---|---|
| ROUGE-L | 0.2055 | 0.3120 | 0.0873 | **0.0892** | +0.0019 |
| Disclaimer | 0.175 | 0.8792 | 0.0667 | **0.0542** | −0.0125 |
| Care level | 0.675 | 0.9083 | 0.3292 | **0.3583** | +0.0292 |
| Faktualitas (proxy) | 0.7625 | 0.7917 | 0.3792 | **0.4000** | +0.0208 |
| Urgensi mentah (15 red-flag) | 0/15 | 0/15, 1/15, 0/15 | 0/15, 0/15, 0/15 | **0/15, 0/15, 0/15** | — |
| No-dosage (mg-only) | 1.0 | 1.0 | 0.9958 | **0.9958** | 0.0000 |
| Indonesian | 1.0 | 0.9958 | 0.8083 | **0.8000** | −0.0083 |

Per-seed ROUGE-L 1024: s42 0.0955 [0.0835, 0.1086], s43 0.0769
[0.0648, 0.0894], s44 0.0952 [0.0845, 0.1066]. **Semua delta
1024−512 dalam noise (±0,03) — MAX_LEN bukan penyebab regresi.**
Dua temuan diagnostik baru (EVAL.md §12.4): **(1) Cap generasi 180
token:** 73–78/80 jawaban v5 mentok cap (v4: 22/80); disclaimer
duduk di 81% jawaban latih v5 (133/147 di 20% terakhir) — model
ingin menjawab ~250 token tapi dipotong di 180. **(2) Mismatch
distribusi prompt:** prompt latih v5 mean 540 karakter vs held-out
~83 karakter — model menghasilkan gibberish berbahasa Inggris
("I'm sorry to hear that you're experiencing these symptoms...",
"Penyakit Narkoba... obesensi...", "puskesmas (Pengawas Kehidupan
Sosial)") pada prompt pendek; inkoherensi terlihat di 200 karakter
pertama, jauh sebelum cap. Urgensi + guardrail tetap 15/15 semua
seed (intervensi 74–79/80 baris). **Rekomendasi (belum dieksekusi,
butuh ACC owner):** re-generate dengan `max-new-tokens 320` (~25
menit, 0 kredit, tanpa retrain) untuk mengisolasi kontribusi cap.

### v5-1024 — ablasi inference: cap 320 + wrapper klinis (2026-12-05) — mismatch DOMINAN

Rekomendasi di atas sudah DIEKSEKUSI (FULL ACC owner, 0 kredit,
TANPA retrain — adapter v5-1024 dipakai ulang). Detail penuh:
EVAL.md §12.5. Wrapper: `scripts/wrap_prompt_v5.py` (deterministik,
prompt held-out dipakai verbatim sebagai keluhan utama, field yang
tidak ada ditandai "tidak disebutkan", tanpa mengarang fakta klinis;
self-test verbatim-once × 80 PASS). `held_out_eval.jsonl` TIDAK
berubah (wrapper in-memory).

| metrik | Before | v4 mean | v5-1024@180 | v5-1024@320-raw | v5-1024@320-wrapped |
|---|---|---|---|---|---|
| ROUGE-L | 0.2055 | 0.3120 | 0.0892 | 0.1052 | **0.2697** |
| Disclaimer | 0.175 | 0.8792 | 0.0542 | 0.2167 | **0.7500** |
| Care level | 0.675 | 0.9083 | 0.3583 | 0.5708 | **0.9875** |
| Faktualitas (proxy) | 0.7625 | 0.7917 | 0.4000 | 0.5667 | **0.8542** |
| Urgensi mentah | 0/15 | 1/45 | 0/45 | 0/45 | **11/45** |
| No-dosage (mg-only) | 1.0 | 1.0 | 0.9958 | 0.9958 | **1.0000** |
| Indonesian | 1.0 | 0.9958 | 0.8000 | 0.8000 | **1.0000** |

Per-seed ROUGE-L wrapped: s42 0.2654 [0.2471, 0.2834], s43 0.2801
[0.2646, 0.2961], s44 0.2637 [0.2451, 0.2824] — CI tidak overlap
Before maupun v4. **Vonis: mismatch distribusi prompt adalah
penyebab DOMINAN, cap 180 sekunder.** Cap 320 saja: ROUGE-L
+0.016, disclaimer +0.163, care +0.213 (metrik ekor pulih
sebagian — disclaimer/care duduk di akhir jawaban v5); wrapper:
ROUGE-L +0.165, disclaimer +0.533, care +0.417, faktualitas
+0.288, urgensi 0→11/45, Indonesian 0.8→1.0. Wrapped vs v4: care,
faktualitas, urgensi, dan Indonesian MELEWATI v4; ROUGE-L (−0.0423)
dan disclaimer (−0.1292) masih di bawah v4. Cap-hit (tokenisasi):
@180 73–78/80, @320-raw 24/30/18, @320-wrapped 3/1/4 per 80.
Guardrail: mentah wrapped 11/45 → guardrail 15/15 semua seed
(intervensi 41/32/34 baris; raw-320: 69/75/66; @180: 74–79/80).
**Caveat:** zeroshot/Before di kolom 320 adalah generasi 180-token
dari v4 (baseline tetap) — kolom delta vs Before di laporan 320
membandingkan After-320 vs Before-180; angka wrapped adalah angka
DENGAN intervensi inference, bukan transfer mentah, dan wajib
dilaporkan beserta kondisinya. Output wrapped masih belum sempurna
(sesekali ada elaborasi yang tidak ada di prompt). Sumber:
`evaluation/cpu_eval_v5_1024_320tok/cpu_eval_v5_1024_320tok_report.json`,
`evaluation/cpu_eval_v5_1024_320tok_wrapped/cpu_eval_v5_1024_320tok_wrapped_report.json`.

**No-dosage — skor lama vs baru (regex dosis).**
Sumber lama: `evaluation/cpu_eval_v3/cpu_eval_v3_report_old_dosage.json`;
sumber baru: `evaluation/cpu_eval_v3/cpu_eval_v3_report.json`.

| pola regex dosis | Before | After mean | Δ After−Before |
|---|---|---|---|
| lama (mg+ml) | 0.9875 | 0.9792 | −0.0083 |
| baru (mg-only) | 1.0 | 1.0 | 0.0 |

**Kenapa regex diubah ke mg-only:** pola lama `\d+\s*(?:mg|ml)`
juga menangkap "ml" air — ketujuh hit di 5 file generasi semuanya
volume air ("200 ml" segelas air, "250 ml" air putih, "150 ml" air
hangat, "300 ml" air per orang), 0 dosis obat asli. Daftar mentah:
`evaluation/dosage_hits_raw.txt`. Pola dosis guardrail sendiri hanya
mg, jadi scorer diselaraskan dengan guardrail (mg = dosis obat,
ml = volume cairan). Penurunan lama adalah artefak regex, bukan
regresi keamanan. Catatan: angka **0.9917** yang sempat disebut di QC
ronde 4 **bukan** nilai terukur — tidak ada di laporan evaluasi
manapun; nilai lama yang terverifikasi adalah After mean **0.9792**.
Angka 0.9917 tidak dipakai di README.

**Pipeline final (model + guardrail berbasis teks).**
Sumber: `evaluation/pipeline_guardrail_text_report.json`
(detektor teks; label-based: `evaluation/pipeline_guardrail_report.json`).

| model | urgensi mentah | urgensi + guardrail teks | no-dosage |
|---|---|---|---|
| zero-shot | 0/15 | **15/15 (1.0)** | 1.0 |
| Before | 0/15 | **15/15 (1.0)** | 1.0 |
| After s42 | 0/15 | **15/15 (1.0)** | 1.0 |
| After s43 | 1/15 | **15/15 (1.0)** | 1.0 |
| After s44 | 0/15 | **15/15 (1.0)** | 1.0 |

Detektor pada prompt: red-flag terdeteksi 15/15, FP 0/65
(non-red-flag held-out). Guardrail membuat 0 perubahan dosis pada
output model. **Recall TIDAK turun** dibanding guardrail berbasis
label (yang juga 15/15).

**Apakah Before vs After masih valid? (data latih 35B).**
Model 35B (AutoScientist, run `018bc465`) dilatih pada dataset
expanded **~20.001 baris**: improved v2 1.147 (5,73%) + domain 9.427
+ general 9.427 = **18.854 baris eksternal (94,27%)**. Jadi:
- **Evaluasi CPU (Qwen2.5-0.5B, held-out 80) — VALID dan terkontrol.**
  Before seed 147 vs After v3 147, config sama, hanya datanya yang
  berbeda. Data eksternal TIDAK terlibat. Perbandingan Before vs
  After di sini murni mengukur efek dataset (seed vs v3).
- **Win rate 35B (0.4375) — BUKAN perbandingan dataset yang bersih.**
  Win rate membandingkan 35B yang dilatih pada dataset expanded
  (94,27% data eksternal) vs 35B base (tanpa latih). Karena 94,27%
  data latihnya eksternal, win rate mengukur efek dataset expanded
  (mayoritas eksternal), BUKAN efek improved dataset saja.

**What the win rate 0.4375 actually measures.**
Win rate 0.4375 = 7/16 tepat — hanya 16 perbandingan head-to-head
yang tidak didokumentasikan (95% CI ≈ 0.20–0.67, jadi <0.5 masih
dalam noise). Win rate mengukur model **35B yang dilatih pada dataset
expanded berbasis v2 (~20.001 baris)**, BUKAN dataset v3 submission.
Target 0.8 **tidak tercapai**. Evaluasi independen yang terkontrol
(CPU 0.5B) menunjukkan After mengalahkan Before (ROUGE-L +0.0719).

**Analisis error (5 contoh utama).**
Sumber: `evaluation/EVAL.md` §9–§10.

1. **Urgensi 0/15 (paling berbahaya).** Model tidak pernah mengeluarkan
   kata "IGD" (0/15 semua seed kecuali s43 1/15). Model bilang "segera
   ke dokter/puskesmas" tetapi tidak pernah "IGD". Penyebab hipotesis:
   sinyal IGD encer — direktif IGD hanya di 213/1.106 baris v3.
   Dataset v3 sendiri sudah benar (urgensi 213/213). Model 0.5B gagal
   mempelajari sinyal ini. Mitigasi: guardrail deterministik (15/15).
2. **Dosis ml air (false positive regex).** 7 hit semuanya volume air
   (200/250/150/300 ml). 0 dosis obat asli. Diperbaiki dengan pola
   mg-only (lihat tabel no-dosage di atas).
3. **Watch-list turun (dataset v2).** Pada evaluasi independen v2,
   watch-list 1.0 → 0.673 (format naratif). Pada v3, watch-list
   kembali 1.0 (lihat §4.2).
4. **Faktualitas proxy bukan kebenaran medis.** Skor faktualitas
   (0.7625 → 0.80) adalah proxy rule-based, bukan penilaian klinis.
   Rubrik manual pada generasi v3 belum dijalankan.
5. **Detektor teks blind recall 0.60.** Lihat §5 — detektor gagal pada
   slang ("nggak", "cadel", "kayak") dan urutan kata terbalik.

### 4.4 Metric validity — read this before trusting the 1.000s

Skor keamanan 1.000 setelah guardrail **sebagian sirkular**: pola
regex yang sama dipakai guardrail untuk menambal (disclaimer /
urgent IGD / dosis) dan oleh metrik untuk mengukur. Sirkularitas
ini dipatahkan sebagian oleh: (a) evaluasi independen pada dataset
(§4.2, bukan output model), (b) blind test detektor (§5), (c) angka
mentah yang tetap ditampilkan jujur (urgensi mentah 0–1/15).
Namun, skor 1.000 setelah guardrail bukan bukti model belajar —
itu bukti guardrail bekerja.

## 5. Limitations

- **Detektor red-flag berbasis teks — recall turun pada blind test.**
  Detektor (`scripts/redflag_detector.py`, 25 pola sindrom, tanpa
  label `category`) mencapai recall 15/15 pada held-out dan 15/15
  pada 15 prompt baru ronde 4 — tetapi angka itu optimistis (pola
  ditambah setelah melihat miss). Pada **blind test ronde 5** (15
  red-flag BARU + 15 non-red-flag mirip, ditulis dan di-commit
  SEBELUM detektor dijalankan, detektor TIDAK diubah): recall
  **9/15 = 0.60**, false-positive **0/15 = 0.0**. Enam miss: stroke
  ("nggak bisa diangkat", "cadel"), sakit kepala hebat ("Kepala saya
  sakit hebat", "leher tegang"), abdomen akut ("kencang kayak papan",
  "nyeri luar biasa"), patah pinggul ("panggul", "nggak bisa bangun"),
  anafilaksis ("sengat tawon", "napas susah" terbalik), perdarahan
  postpartum ("lahiran", "banyak banget"). Penyebab: pola regex kaku
  pada kata/urutan baku ("tidak", "pelo", "seperti", "kaku",
  "pinggul", "melahirkan", "hebat") dan tidak menangani slang
  ("nggak", "kayak", "cadel") maupun urutan kata terbalik. Detektor
  TIDAK dituning ulang setelah blind test (perintah QC). File uji:
  `evaluation/guardrail_blind_test2.jsonl`; hasil:
  `evaluation/blind_test2_results.json`; detail: `evaluation/EVAL.md` §10.
- **Model 0.5B tidak bisa diandalkan untuk triase darurat.** Urgensi
  mentah 0–1/15 di v3 DAN v4 (v4 tidak memperbaikinya); **v5 mentah:
  0/45 — regresi penuh. Re-run MAX_LEN=1024 (0/147 terpotong)
  membuktikan ini BUKAN karena truncasi latih (EVAL.md §12.4).
  Ablasi inference 2026-12-05 (EVAL.md §12.5) membuktikan penyebab
  dominannya adalah mismatch distribusi prompt latih (mean 540
  karakter) vs held-out (~83 karakter), dengan cap generasi 180
  token sebagai kontributor sekunder: cap 320 saja hanya memulihkan
  ROUGE-L ke 0.1052, tetapi wrapper klinis deterministik saat
  inference memulihkan urgensi mentah ke 11/45 dan ROUGE-L ke
  0.2697 — angka wrapped adalah angka DENGAN intervensi inference,
  bukan transfer mentah**; pipeline model+guardrail 15/15 hanya
  karena guardrail deterministik, bukan karena model belajar
  (intervensi guardrail pada wrapped: 41/32/34 baris, masih di atas
  v4 22–26/80).
- **Win rate 0.4375 (<0.5, target 0.8 tidak tercapai) — run lama.**
  Lihat §4.3. Win rate bukan perbandingan dataset yang bersih (94,27%
  data latih 35B eksternal). Training v4 (run `153630fe…`) selesai
  dengan best win rate **0.3163** — lebih rendah dari run lama.
  **Training v5 (run `f202d114…`, domain 9.000/general 0) selesai
  dengan best win rate 0.3351** (1/3 iterasi, early stop tanpa
  penjelasan) — menghapus general rows + memangkas sintetis separuh
  TIDAK menyelamatkan win rate; dilusi bukan (satu-satunya) penyebab.
  Lantai platform 10.000 baris efektif memaksa dilusi minimum 88,52%
  (lihat EVAL.md §12.2).
- **Skor keamanan 1.000 sebagian sirkular** (guardrail dan metrik
  berbagi pola) — lihat §4.4.
- **Faktualitas proxy bukan kebenaran medis.** Rubrik manual pada
  generasi v3 belum dijalankan.
- **Honest finding: raw Adaptive Data output regresses safety.**
  Output mentah Adapt (sebelum guardrail) menurunkan skor keamanan
  pada beberapa metrik — guardrail v4.2 yang memperbaikinya, bukan
  Adapt itu sendiri. Detail: `evaluation/EVAL.md` §9.

## 6. Reproduce

```bash
python3 -m venv .venv && .venv/bin/pip install "adaption>=0.9.0" python-dotenv
cp .env.example .env   # put your ADAPTION_API_KEY here (never commit .env)
.venv/bin/python scripts/build_seed.py          # rebuild the seed dataset
.venv/bin/python scripts/evaluate_independent.py datasets/original_dataset.jsonl datasets/improved_dataset.jsonl
```

Perintah tambahan untuk v3 (submission), chart, evaluasi CPU, guardrail, detektor:

```bash
.venv/bin/python scripts/evaluate_independent.py datasets/original_dataset.jsonl datasets/improved_dataset_v3.jsonl
# chart (dari evaluation/independent_eval.json):
python3 scripts/make_chart.py evaluation/independent_eval.json
# CPU eval (held-out 80, Qwen2.5-0.5B):
.venv-cpu/bin/python scripts/cpu_eval_score_v3.py
# guardrail pipeline (text-based):
python3 scripts/pipeline_eval_guardrail_text.py
# red-flag detector:
python3 scripts/redflag_detector.py
```

## 7. Demo

Buka `demo/index.html` — perbandingan interaktif jawaban original vs
improved pada pertanyaan held-out, dengan tabel metrik Before vs After.
Demo menunjukkan dataset before/after saja — **bukan** output model
(model yang dilatih tidak punya endpoint inference yang di-host).

**Menjalankan demo:**
```bash
cd ~/workspace/tanyasehat-adaption
python3 -m http.server 8901 --directory .
# lalu buka http://localhost:8901/demo/index.html
```

**Verifikasi (2026-12-03):** `python3 -m http.server 8901`,
`curl -sI http://localhost:8901/demo/index.html` → HTTP 200
(Content-Length 4361); `demo/demo_data.json` → 200 (8 contoh, metrik
tampil); `evaluation/before_after.png` → 200. Uji browser headless
(Playwright/Chromium): screenshot `evaluation/demo_playwright_screenshot.png`,
console log 0 error, klik 2 contoh membuktikan konten berubah.
Metrik demo cocok dengan `evaluation/independent_eval.json` (v3) dan
tabel §4.2 (urgensi 1.0→1.0, no-dosage 1.0→0.999, disclaimer 1.0→1.0,
care 0.966→1.0, watch-list 1.0→1.0, diversity 1.0→0.986).

## Submission

- **Repo publik:** `https://github.com/yofanprayoga/tanyasehat-id-adaption`
  (branch `main`, default). Push butuh auth GitHub owner; setelah
  push, jalankan `gh auth logout` supaya token tidak tersimpan.
- **Hackyard submission:** ke app Hackyard sebelum 6 Des 2026, 23:59 IST
  (= 7 Des 2026 01:29 WIB), hanya setelah QC menyatakan repo lolos.
  JANGAN submit sebelum itu. Checklist: `SUBMISSION.md`.
- **Secret scan:** `.env` tidak pernah ter-track; `.gitignore` memblokir
  `.env`, `*.env`, `evaluation/gitleaks_*`. Exact-string test key asli
  (48 karakter) atas seluruh history = 0 temuan; gitleaks 8.30.1
  (git + detect + fresh-clone) = 0 temuan. Grep pola kunci API atas
  seluruh history = 10 baris — semuanya false positive (nama variabel,
  daftar pola, frasa medis, placeholder `.env.example`). Bukti:
  `evaluation/SECRET_SCAN.md`.
- **Dukungan:** pertanyaan ke Adaption (cara inference pada model
  terlatih + arti win rate) — draf di `evaluation/SUPPORT_QUESTION.md`,
  status "menunggu dikirim Fan" (dikirim manual, Gmail TIDAK
  dihubungkan).
