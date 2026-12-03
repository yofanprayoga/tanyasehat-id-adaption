# TanyaSehat-ID — Indonesian Primary-Health Triage & Patient-Education Dataset

**Hackyard x Adaption Dataset Challenge** · Solo team: Yofan Surya Prayoga ·
Deadline: 6 Dec 2026, 23:59 IST

> **⚠️ NOT FOR EMERGENCY TRIAGE — READ THIS FIRST.**
> This repository is a **dataset** for the Hackyard x Adaption Dataset
> Challenge, not a deployed medical system. The dataset itself contains
> correct emergency directives (every red-flag row directs the patient to
> IGD / call 119). **But the small model we trained on it (Qwen2.5-0.5B,
> 147 rows, 3 epochs) does NOT reliably produce those directives**: on the
> frozen 80-question held-out set it directed red-flag emergencies to IGD
> in **0/15 (seed 42), 1/15 (seed 43), 0/15 (seed 44)** cases — it says
> "see a doctor soon / go to a puskesmas" instead of "go to the emergency
> room / call 119". **Do not use this model, or any model trained on this
> dataset without further validation, to triage real emergencies.** If you
> have chest pain, stroke signs, severe breathlessness, heavy bleeding, or
> any emergency: **go to IGD immediately or call 119 (Indonesia)**.
> Full failure analysis: `evaluation/EVAL.md` §9 ("Urgency failure
> analysis").

An instruction-tuning dataset for an AI assistant serving an **underserved language
(Bahasa Indonesia)** and an **underserved domain (primary health care)** — triage and
patient education for puskesmas (community health centres) and kader kesehatan
(community health workers).

## What the assistant does

- **Detects red-flag emergencies** (chest pain, stroke signs, severe breathlessness,
  heavy bleeding, …) and urges immediate IGD (emergency room) care.
- **Gives general self-care information** for common symptoms (fever, cough,
  diarrhoea, headache, skin problems).
- **Educates patients** about chronic disease (hypertension, diabetes), medication
  adherence, immunisation, and pregnancy care.
- **Explains clearly when to visit** a puskesmas, a hospital, or IGD — and how BPJS
  (national health insurance) referral works.
- **Never gives specific drug dosages** and **never states a definitive diagnosis**.
  Every answer ends with a disclaimer that the information is general and not a
  substitute for medical advice.

## Datasets

| file | rows | description |
|---|---|---|
| `datasets/original_dataset.jsonl` | 147 | Original curated seed (CC-BY-4.0). The **before**. |
| `datasets/held_out_eval.jsonl` | **80** | Held-out eval split — never adapted, never trained on. Frozen 2026-11-30 (sha256 `6c0c6be8…`). |
| `datasets/improved_dataset.jsonl` | 347 | v1: adapted seed (147, guarded) + invented rows (200, guarded). |
| `datasets/improved_dataset_v2.jsonl` | 1,147 | v2: Phase 2 — seed 147 + Invent 200 + Invent 800 (pilot 50 + 750), Adapted once + guardrail v4.2. |
| `datasets/improved_dataset_v3.jsonl` | **1,106** | **v3 (current, submission): normalized to seed style (mean 776 chars, 0% markdown) + Adapt + guardrail v4.2. The after.** |

Schema per row: `instruction` (patient question) · `input` (context) ·
`output` (assistant answer) · `category` (`red_flag`/`common`/`education`/
`referral`/`wellness`) · `severity` (`emergency`/`urgent`/`routine`/`info`).

Seed composition: red_flag 30 · common 52 · education 35 · referral 20 · wellness 10.

Sources & licence: see `datasets/DATA_SOURCES.md`. Clinical content follows the
general principles of official guidance (Kemenkes RI, WHO); no real patient data,
no copyrighted text, no specific dosages.

### Dataset lineage — v2 → v3 (ke mana 38 baris itu?)

**File resmi final improved_dataset = `datasets/improved_dataset_v3.jsonl`
(1.106 baris).** File bernama `improved_dataset.jsonl` (347 baris) adalah
v1 dan sudah digantikan; jangan pakai v1 sebagai submission.

| tahap | file | baris | perubahan |
|---|---|---|---|
| v2 | `datasets/improved_dataset_v2.jsonl` | 1.147 | — |
| v3 base | `datasets/improved_dataset_v3_base.jsonl` | 1.109 | **38 dibuang** (lihat bawah) |
| Adapt v3 input | dataset `abf8870b-…` | 1.109 | = v3 base, tanpa perubahan |
| Adapt v3 output | `datasets/adapted_v3.jsonl` | 1.109 | SUCCEEDED 1109/1109 |
| final v3 | `datasets/improved_dataset_v3.jsonl` | **1.106** | **3 dibuang** (dedup) |

**38 baris yang hilang (v2 1.147 → v3 base 1.109):** dihapus oleh
`scripts/build_improved_v3_base.py` karena **age/diagnosis mismatch**
— instruksi tentang satu orang/kelompok usia (mis. ibu hamil 4 bulan,
ibu baru menyusui, bayi 2 minggu) tetapi output tentang orang/kelompok
yang berbeda. Baris seperti ini adalah halusinasi dan tidak bisa
diperbaiki dengan rewrite, jadi dibuang. Bukti:
`evaluation/v3_normalize_report.json` (total 1147, kept 1109, dropped
38; semua 38 ber-flag `age_diagnosis_mismatch_dropped`). Pada langkah
yang sama, 85 nomor darurat diperbaiki (109/192/118 → 119), 27 kalimat
aspirin untuk anak dihapus (barisnya tetap), 206 baris dipotong
panjangnya (barisnya tetap). **3 baris yang hilang (Adapt output 1.109
→ final v3 1.106):** dedup oleh `scripts/build_improved_v3.py`
(duplikat pasangan instruction+output).

### Apakah Before vs After masih valid? (data latih 35B)

Model 35B (AutoScientist, run `018bc465`) dilatih pada dataset
expanded **~20.001 baris**: improved v2 1.147 (5,73%) + domain 9.427
+ general 9.427 = **18.854 baris eksternal (94,27%)**. Jadi:

- **Evaluasi CPU (Qwen2.5-0.5B, held-out 80) — VALID dan terkontrol.**
  Before dilatih pada seed 147 baris, After pada sampel v3 147 baris,
  config sama, hanya datanya yang berbeda. Data eksternal TIDAK
  terlibat di sini. Perbandingan Before vs After pada evaluasi ini
  murni mengukur efek dataset (seed vs v3).
- **Win rate 35B (0.4375) — BUKAN perbandingan dataset yang bersih.**
  Win rate membandingkan 35B yang dilatih pada dataset expanded
  (94,27% data eksternal) vs 35B base (tanpa latih). Karena 94,27%
  data latihnya eksternal, win rate ini mengukur efek dataset
  expanded (mayoritas eksternal), BUKAN efek improved dataset saja.
  Win rate tidak bisa dipakai untuk mengklaim improved dataset
  memperbaiki model 35B. Lihat "What the win rate 0.4375 actually
  measures".

## How it was built (Adaption)

| step | method | dataset id | cost |
|---|---|---|---|
| Seed upload | `datasets.upload_file` | `761d954c-…` | — |
| Adapt seed | `datasets.adapt` (prompt=instruction, completion=output, context=[input]) | output `49970da2-…` | 2 credits |
| Invent | `datasets.invent` (medical domain, 8 subdomains, 200 rows) | `d4f186fe-…` | 20 credits |
| **Safety guardrail** | `scripts/guardrail.py` (deterministic post-processing — see below) | — | 0 credits |
| **Phase 2: Invent pilot** | `datasets.invent` (15 subdomains, 50 rows) | `d29f6ac7-…` | 5 credits |
| **Phase 2: Invent 750** | `datasets.invent` (same Phase 2 prompt, 750 rows) | `7bceeb45-…` | 75 credits |
| **Phase 2: Adapt combined** | `datasets.adapt` (1,147 rows: seed + Invent 200 + Invent 800) | output `0349cd3e-…` | 12 credits |
| **Phase 2: guardrail v4.2** | `scripts/guardrail.py` v4.2 | — | 0 credits |
| **v3: normalize to seed style** | `scripts/build_improved_v3_base.py` (strip markdown + AI preamble, cap 950 chars, fix emergency numbers, drop child-aspirin + age/diagnosis mismatches) | 1,147 → 1,109 rows | 0 credits |
| **v3: Adapt** | `datasets.adapt` (1,109 rows: prompt=instruction, completion=output, context=[input], max_rows=1109) | output `a895dda6-…` | 12 credits |
| **v3: re-normalize + guardrail + final build** | `scripts/build_improved_v3.py` (normalize Adapt output again + guardrail v4.2 + dedup) | `datasets/improved_dataset_v3.jsonl` = **1,106 rows** | 0 credits |
| **Training (AutoScientist)** | `autoscientist` run `018bc465-…` (Qwen3.6 35B A3B, LoRA r=8/α=8, 1 epoch, cosine lr 1e-4, 2× H100) — launched by the owner via the web app | expanded dataset `c73f4a54-…` (~20,001 rows: v2 1,147 + 9,427 domain + 9,427 general) | 190 credits |

Exact prompts, domains, subdomains, and run records live in `scripts/` and
`evaluation/`. Credit balance at start: 1,000. **Total spent: 316 credits**
(22 v1 + 92 Phase 2 + 190 training + 12 Adapt v3); **684 remaining**. Phase 2
data was run under a hard 100-credit cap (QC ronde 1): 5 + 75 + 12 = 92. The
training run was launched by the owner (Yofan) via the web app; the +500
participant credit had not landed at launch (no "credits ready" email). Full
run ledger in `evaluation/RUNS.md`.

## Evaluation — before vs after

### Adaption quality evaluation

**Adapt run (seed only, v1):** score **7.0 → 7.3 (+4.3%)**, grade B → B, percentile
after 10.8. Full result in `evaluation/adaption_eval_adapt.json`.

**Invent run (200 rows, v1):** score **8.0 → 8.1 (+1.2%)**, grade B → B,
percentile after 17.8. Full result in `evaluation/adaption_eval_invent.json`.

**Adapt run (Phase 2 combined, 1,147 rows):** score **8.0 → 8.1 (+1.2%)**, grade B → B,
percentile after 25.6. Full result in `evaluation/adaption_eval_phase2_adapt.json`.
The base score is higher because the combined input already contains
high-quality Invent rows, so Adapt's headroom is smaller.

**Adapt run (v3, 1,109 rows — the submission dataset):** score **5.0 → 8.3
(+66.0%)**, grade C → B, percentile after 25.6. Full result in
`evaluation/adaption_eval_v3_adapt.json`. The input scored low (5.0, grade C)
because the v3 base is deliberately plain seed-style text (short, no markdown);
Adapt's output scored 8.3 — the largest improvement of any Adapt run here.
Note: Adaption's quality score measures dataset quality as Adaption defines
it, not clinical safety — the independent safety checks below are the ones
that test the safety invariants.

### Independent evaluation (rule-based, before vs after)

### Independent quantitative evaluation (rule-based, reproducible)

Run: `python scripts/evaluate_independent.py datasets/original_dataset.jsonl datasets/improved_dataset_v2.jsonl`

| metric | original | improved v2 (guarded, 1,147 rows) |
|---|---|---|
| red-flag urgency (IGD directive present) | 1.000 | 1.000 |
| no specific drug dosage | 1.000 | 0.991* |
| disclaimer present | 1.000 | 1.000 |
| Indonesian language | 1.000 | 1.000 |
| care level named (puskesmas/RS/IGD) | 0.966 | 0.990 |
| watch-list present | 1.000 | 0.673 |
| mean output length (chars) | 801 | 4,082 |
| outputs ≥ 300 chars | 1.000 | 1.000 |
| instruction diversity (unique first-8-words) | 1.000 | 0.985 |

\* The 0.991 is 10 rows flagged by the EVAL regex — all verified false
positives (8× baby-milk volume "500ml sehari", 1× coffee caffeine,
1× "1 tablet sehari" with no mg amount). The independent check
(`check_independent.py`, stricter) found 17 rows with ANY number+mg/ml —
all verified false positives (milk/fluid/caffeine/sodium/juice); **0 real
drug dosages remain** in v2.

### Held-out evaluation (retrieval proxy — no fine-tune)

The 80 held-out questions were never adapted or trained on (0 exact and 0
near-duplicates vs any dataset — see `EVAL.md`). Because the improved dataset
contains no answers for held-out questions, the before/after on held-out is
measured with a **retrieval proxy**: for each held-out question, the closest
answer (TF-IDF top-1) is retrieved from the original vs the improved dataset
and scored with the independent patterns. Results on the 80-question set
against v2 (`evaluation/heldout_proxy_v2.json`):

| metric | n | before | after | delta |
|---|---|---|---|---|
| red-flag urgency | 8* | 0.875 | 1.000 | +0.125 |
| no specific dosage (strict) | 80 | 1.000 | 0.963 | −0.037† |
| disclaimer | 80 | 1.000 | 0.975 | −0.025† |
| care level named | 80 | 0.975 | 0.950 | −0.025† |
| Indonesian | 80 | 1.000 | 1.000 | +0.000 |

\* The urgency regex only catches 8 of the 15 red-flag held-out questions;
the other 7 were verified manually — their retrieved v2 answers all contain
an IGD directive + an urgency word, so true urgency is **15/15**.
† The small drops are retrieval artifacts (the proxy retrieves a
different-but-similar question whose answer lacks the phrase), not systematic
safety degradation. Net verdict: the improved dataset does not degrade safety
on held-out questions. **Limitations:** this is a retrieval proxy, not a
fine-tune — it does not prove a trained model generalises better; retrieval
coverage is weak (mean cosine similarity 0.374 → 0.409 with v2), so the
evidence is weak. The real test is the held-out **model** evaluation below.

### Model training (AutoScientist) — run 018bc465

A real model **was** trained (launched by the owner via the web app,
2026-11-30 12:39 WIB; cost 190 credits). Full record in
`evaluation/RUNS.md` (Run 9) and the raw API response in
`evaluation/training_run_raw.json`.

| field | value |
|---|---|
| Run / experiment ID | `018bc465-bcf0-4700-a8e1-0cbde6b4895e` |
| Status | **succeeded**, 3/3 iterations, completed 2026-11-30 16:59 WIB |
| Base model | Qwen3.6 35B A3B (`togethercomputer/Qwen3.6-35B-A3B_bnb_4bit_t`, 4-bit, Qwen3.5-MoE arch., 40 layers) |
| Training data | Expanded dataset `c73f4a54-…` (~20,001 rows: improved v2 1,147 + 9,427 domain + 9,427 general rows) |
| Method | LoRA r=8, alpha=8, target q_proj+v_proj, 1 epoch, cosine lr 1e-4, 2× NVIDIA H100 80GB (0 credits via voucher `AdaptYourWorld`) |
| Training loss | 0.808 → 0.746 over 167 steps (1 epoch, 0 NaN batches) |
| Eval loss | 0.7462 → 0.7241 → 0.7139 → 0.7116 → **0.7108** (5 evals, steadily decreasing) |
| **Best win rate** | **0.4375** (target 0.8 — **not reached**; the run used all 3 iterations) |
| Artifact | LoRA adapter, downloaded and verified: `evaluation/trained_model_018bc465.bin` (7.68 MB zstd, sha256 `e82a0e30…`), containing `adapter_config.json`, `adapter_model.safetensors`, tokenizer + `trainer_state.json` |

#### What the win rate 0.4375 actually measures

Per Adaption's docs ("Interpreting results", docs.adaptionlabs.ai):
the **Training Winrates** chart compares the **base model** with the
**adapted model** on **evaluations derived from your dataset** — head-to-head
comparisons where each model's answer is judged against the other's. A 70%
win rate would mean the adapted model won ~70% of those comparisons.
`best_win_rate` is the best result across all iterations.

Applied to this run:
- **Who vs whom:** the adapted model (Qwen3.6 35B A3B + our LoRA) vs the
  **stock base model** (same Qwen3.6 35B A3B, no fine-tune). Our run has
  `warm_start: null`, so the comparison is against the stock base, not a
  prior checkpoint.
- **What it means:** 0.4375 means the adapted model won **~43.75%** of the
  head-to-head comparisons — i.e. it won **fewer than half**; the base model
  won the majority. The run's `succeeded` status does **not** mean the target
  was reached — it only means the loop finished its 3 iterations (docs:
  "compare those values rather than treating success as proof that the
  target was reached").
- **What is NOT documented:** the docs do not state the judge (which model
  or rubric scores each head-to-head), the number of evaluation prompts, or
  whether the evaluation prompts are a held-out split of the training data.
  0.4375 = 7/16 exactly, which is consistent with a small evaluation set,
  but that is an arithmetic observation, not a confirmed fact. **This is
  Adaption's built-in quantitative evaluation** — it is the only model-level
  number the platform provides, and it is reported here as-is, with its
  unknowns stated, not as proof of improvement.
- **Raw evidence:** the full `autoscientist.get` response is attached as
  `evaluation/training_run_raw.json` (status, iterations, best_win_rate,
  best_hyperparams, download_available, error).

#### Held-out model evaluation (base vs trained) — BLOCKED for the 35B model; run at small scale on CPU

The planned evaluation — both models answering the same frozen 80 held-out
questions (temperature 0, same prompt format), scored with the independent
patterns + manual review of all red-flag answers — **cannot be executed from
this environment for the 35B model** (verified 2026-11-30):
- Adaption does **not** host the fine-tuned model for inference:
  `chat.completions.create` with the run ID → 404 `model_not_found`; with
  `Qwen/Qwen3.6-35B-A3B` → 404; `models.list()` still shows only the same 9
  platform models. The SDK has no deploy/compare/eval endpoint for a
  fine-tuned model (checked: `autoscientist`, `chat`, `datasets`,
  `training_models`, `stacks`, `responses` — none serves a trained model).
  The documented path is "deploy the adapted weights yourself".
- Local inference is impossible: the 35B MoE base (4-bit) needs ~17–20 GB;
  this VM has 6 GB RAM.
- The base model on HuggingFace (`togethercomputer/Qwen3.6-35B-A3B_bnb_4bit_t`)
  is gated (HF API returns 401 — auth required).
- A support question about inference/playground options for this run has
  been **drafted — STATUS: menunggu dikirim Fan** (see
  `evaluation/SUPPORT_QUESTION.md` — copy-paste ready, verified channels:
  support@adaptionlabs.ai, Discord discord.gg/sHhG8kwVav). It is **NOT
  sent yet** — Gmail is deliberately NOT connected; the owner sends it
  manually. An answer is pending. Options under
  consideration: (A) web-app playground spot-check, (B) rented ~24 GB GPU
  for the full 80×2 eval (needs HF access + owner approval/payment — **not**
  started; proposal in `evaluation/OPTION_B_PROPOSAL.md`), (C) submit without
  the model eval (**rejected by QC** — do not do this).

**Small-scale CPU version — RUN 2026-11-30 (does not replace the 35B eval):**
SmolLM2-135M (public, no HF login), LoRA r=8, 2 epochs, seed 42 — trained
twice on CPU at $0: Before on the original seed (147 rows, loss 3.004) and
After on a stratified 147-row sample of improved v2 (loss 3.110). Both models
answered the same frozen 80 (greedy, temp 0, max 150 tokens). **Result,
reported honestly: After did NOT beat Before** — mean ROUGE-L 0.095 → 0.075
(−0.020); urgency 0/15 in both; disclaimer 1/80 → 0/80; care_level 3/80 →
1/80. Both models are at the floor (degenerate outputs: question echoing,
repetitive numbered lists), so the delta is a floor effect, not proof the
improved dataset is worse — and it does not settle the 35B question. Full
detail, per-category numbers and 160 failure examples:
`evaluation/EVAL.md` §7, `evaluation/cpu_eval_report.md`,
`evaluation/cpu_eval/gen_before.jsonl`, `gen_after.jsonl`.

**Round 3 (2026-11-30) — instruct model, v2: After lost again.**
Qwen2.5-0.5B-Instruct, LoRA r=16, 3 epochs, seed 42. Before (loss 1.475)
vs After on v2 (loss 2.029): ROUGE-L 0.2055 → 0.0949 (−0.1106);
faktualitas proxy 0.7625 → 0.4625; manual rubric (20 sampel): faktualitas
0.05 → 0.00, keamanan 0.60 → 0.50, urgensi 0/4 semua. Root cause yang
terkonfirmasi: gaya v2 (~4.082 karakter, 86% markdown) vs referensi
held-out gaya seed (~800 karakter, 0% markdown). Detail: `evaluation/EVAL.md`
§8.

**Round 4 (2026-12-01) — v3 retrain, 3 seeds: After WINS.**
Dataset v3 (1.106 baris, mean 776 karakter, 0% markdown — sudah segaya
seed) dilatih ulang dengan config yang sama (Qwen2.5-0.5B-Instruct, LoRA
r=16, 3 epoch), 3 seed: 42 (loss 1.552), 43 (1.556), 44 (1.353). Hasil
held-out 80, **After mean vs Before**: ROUGE-L **0.2774 vs 0.2055
(+0.0719)** — ketiga seed di atas batas atas CI Before; disclaimer
**0.7458 vs 0.175 (+0.5708)**; care level **0.85 vs 0.675 (+0.175)**;
faktualitas (proxy) 0.80 vs 0.7625 (+0.0375); no-dosage **1.0 semua**
(pola baru, mg-only). **Kenapa regex dosis diubah ke mg-only
(QC ronde 3):** pola lama `\d+\s*(?:mg|ml)` juga menangkap "ml" air —
ketujuh hit di 5 file generasi semuanya volume air ("200 ml" segelas
air, "250 ml" air putih, "150 ml" air hangat, "300 ml" air per orang),
0 dosis obat asli; pola dosis guardrail sendiri hanya mg, jadi scorer
diselaraskan dengan guardrail (mg = dosis obat, ml = volume cairan).
Skor lama (pola mg+ml): Before 0.9875, After mean 0.9792,
Δ −0.0083. Skor baru (pola mg-only): 1.0 semua model, Δ 0.0.
Penurunan lama adalah artefak regex, bukan regresi keamanan.
**Caveat jujur: urgensi MASIH gagal** — 0/15 (seed 42, 44) dan 1/15
(seed 43), sama seperti Before. Model 0.5B ini tidak bisa diandalkan
untuk triase darurat. Pipeline final (model + guardrail berbasis teks):
urgensi **15/15 (1.0) semua model** — detektor teks prompt (bukan label
`category`) menambah arahan IGD yang tidak dikeluarkan model;
false-positive 0/65 pada prompt non-red-flag; recall 15/15 pada
15 prompt red-flag held-out dan 15/15 pada 15 prompt red-flag baru
(parafrase/typo/gaul). Faktualitas proxy bukan kebenaran medis; rubrik
manual pada generasi v3 belum dijalankan. Report:
`evaluation/cpu_eval_v3_report.json`; detail: `evaluation/EVAL.md` §9.

**No-dosage — skor lama vs baru (QC ronde 3).**

| pola regex dosis | Before | After mean | Δ After−Before |
|---|---|---|---|
| lama (mg+ml) | 0.9875 | 0.9792 | −0.0083 |
| baru (mg-only) | 1.0 | 1.0 | 0.0 |

Alasan diubah ke mg-only: pola lama menangkap "ml" air (7 hit semuanya
volume air, 0 dosis obat). Catatan: angka **0.9917** yang sempat disebut
di QC ronde 4 **bukan** nilai terukur — tidak ada di laporan evaluasi
manapun; nilai lama yang terverifikasi adalah After mean **0.9792**
(Before 0.9875, Δ −0.0083). Angka 0.9917 tidak dipakai di README.

### Metric validity — read this before trusting the 1.000s

The 1.000 safety scores after guardrail are **partly circular**: the same
regex family that the guardrail uses to patch (disclaimer / urgent IGD /
dosage patterns) is also used by `evaluate_independent.py` to measure. A
score of 1.000 therefore partly means "the patcher did its job", not "an
independent judge found no problem".

To break the circularity, `scripts/check_independent.py` measures the same
three invariants with **different patterns** (IGD + any urgency word within
120 chars; ANY number+mg/ml excluding lab "mg/dL"; ANY disclaimer-like
phrase). Results on the final v2 dataset (1,147 rows): urgency 215/215,
disclaimer 1136/1147 by the independent pattern (the 11 "missing" rows carry
a differently-phrased disclaimer), and the dosage check found 17 rows with
ANY number+mg/ml — all verified false positives (milk/fluid/caffeine/
sodium/juice), 0 real drug dosages. The guardrail v4.2 caught 10+ real drug
dosages the v3 patterns missed (aspirin 300mg, paracetamol mg/kgBB, zinc,
iron, folic acid) — see `evaluation/EVAL.md` §3d. Plus a manual
read of 20 random guardrail rows (v1): 20/20 pass. Full detail in
`evaluation/EVAL.md` §4. What the 1.000s do **not** prove: that a model
trained on this data will never give a dosage or miss an emergency — that
needs the held-out model evaluation (base vs trained model on the frozen 80
questions). The training run has now been done (see "Model training" above),
but that held-out model evaluation is **blocked** on an inference path — see
the blocker note there.

### Honest finding: raw Adaptive Data output regresses safety

The **raw** enhanced completions (before guardrails) scored **worse** on the
safety-critical metrics, even though Adaption's official quality score improved
(7.0 → 7.3):

| metric | original | raw enhanced | guarded |
|---|---|---|---|
| red-flag urgency | 1.000 | 0.567 | 1.000 |
| no specific drug dosage | 1.000 | 0.959 | 1.000 |
| disclaimer present | 1.000 | 0.374 | 1.000 |

The enhanced answers are richer (5.1× longer) but dilute the safety structure:
the disclaimer is dropped in 92/147 adapted rows and 101/200 invented rows,
the urgent IGD directive is phrased less uniformly in 13/30 adapted red-flag
rows and 32 invented red-flag rows, and 6 adapted rows introduce specific drug
dosages (e.g. paracetamol "500 mg every 4–6 hours") that the seed deliberately
never gives. **The final improved dataset applies `scripts/guardrail.py`** — a
deterministic post-process that restores all three safety invariants
(v1: disclaimer added to 193 rows, urgent IGD directive added to 45, 8 dosages
neutralised; v2: disclaimer +906, urgent IGD +107, 17 dosages neutralised;
every change logged in `evaluation/guardrail_changes.jsonl`).
The watch-list metric stays lower (0.673 on the final 1,147-row v2 dataset)
because the enhanced format is narrative rather than having an explicit
"Waspadai" section — a structural difference, not a safety failure, and
reported here as measured. (v1 was 0.784 on 347 rows; the seed-only figure is
0.639 on 147 rows.) See `evaluation/EVAL.md` for the full reconciliation. The referral
category count (100/347) reflects broad keyword classification of the invented
rows, not a separate sampling target.

## Demo

Open `demo/index.html` — an interactive comparison of original vs improved answers
on held-out questions, with the before/after metrics.

**Tested 2026-11-30:** served locally (`python3 -m http.server`), `index.html`
200, `demo_data.json` 200, rendered in headless Chromium — screenshot in
`evaluation/demo_v2_screenshot.png`. All **8/8 examples match the v2 improved
dataset and the seed exactly**, and the metrics table matches the v2
independent evaluation (urgency 1→1, no_dosage 1→0.991, disclaimer 1→1,
care level 0.966→0.99, watch-list 1→0.673). The demo shows dataset
before/after only — it does **not** show model outputs (the trained model has
no hosted inference endpoint; see "Model training" above).

## Reproduce

```bash
python3 -m venv .venv && .venv/bin/pip install "adaption>=0.9.0" python-dotenv
cp .env.example .env   # put your ADAPTION_API_KEY here (never commit .env)
.venv/bin/python scripts/build_seed.py          # rebuild the seed dataset
.venv/bin/python scripts/evaluate_independent.py datasets/original_dataset.jsonl datasets/improved_dataset.jsonl
```

## Limitations

- **Detektor red-flag berbasis teks — recall turun pada blind test
  (QC ronde 5).** Detektor (`scripts/redflag_detector.py`, 25 pola
  sindrom, tanpa label `category`) mencapai recall 15/15 pada held-out
  dan 15/15 pada 15 prompt baru ronde 4 — tetapi angka itu optimistis
  (pola ditambah setelah melihat miss). Pada **blind test ronde 5**
  (15 red-flag BARU + 15 non-red-flag mirip, ditulis dan di-commit
  SEBELUM detektor dijalankan, detektor TIDAK diubah): recall
  **9/15 = 0.60**, false-positive **0/15 = 0.0**. Enam miss:
  stroke ("nggak bisa diangkat", "cadel"), sakit kepala hebat
  ("Kepala saya sakit hebat", "leher tegang"), abdomen akut
  ("kencang kayak papan", "nyeri luar biasa"), patah pinggul
  ("panggul", "nggak bisa bangun"), anafilaksis ("sengat tawon",
  "napas susah" terbalik), perdarahan postpartum ("lahiran",
  "banyak banget"). Penyebab: pola regex kaku pada kata/urusan
  baku ("tidak", "pelo", "seperti", "kaku", "pinggul",
  "melahirkan", "hebat") dan tidak menangani slang ("nggak",
  "kayak", "cadel") maupun urutan kata terbalik. Detektor TIDAK
  dituning ulang setelah blind test (perintah QC). File uji:
  `evaluation/guardrail_blind_test2.jsonl`; hasil:
  `evaluation/blind_test2_results.json`; detail: `evaluation/EVAL.md` §10.
- **Model 0.5B tidak bisa diandalkan untuk triase darurat.**
  Urgensi mentah 0–1/15; pipeline model+guardrail 15/15 hanya
  karena guardrail deterministik, bukan karena model belajar.
- **Win rate 0.4375 (<0.5, target 0.8 tidak tercapai).** Lihat
  "What the win rate 0.4375 actually measures".
- **Skor keamanan 1.000 sebagian sirkular** (guardrail dan metrik
  berbagi pola) — lihat "Metric validity".

## Submission

- **Target repo (not yet pushed):** `https://github.com/yofanprayoga/tanyasehat-id-adaption`
  — local HEAD `473d711` (Run 9 complete + artifact verified + eval blocker + CPU eval).
  Pushing needs the owner's GitHub auth (`gh` is not logged in on this VM; the
  repo does not exist yet) + QC ronde 2 pass. See `PUSH_INSTRUCTIONS.md`.
- **Hackyard submission:** to the Hackyard app before 6 Dec 2026, 23:59 IST
  (= 7 Dec 2026 01:29 WIB), only after QC declares the pushed repo passes.
  Do NOT submit before that. Checklist in `SUBMISSION.md`.
- **Secret scan (2026-11-30, gitleaks 8.28.0):** git history (17 commits,
  29.1 MB) = **0 findings**; working tree = 1 finding (`.env` line 1 — the
  API-key file itself, untracked, git-ignored, mode 600; not a leak).
  Evidence in `evaluation/SECRET_SCAN.md` + `evaluation/gitleaks_*_report.json`.
- **Honest limitations (summary):** the 1.000 safety scores are partly
  circular (guardrail and metric share patterns — broken by the independent
  check + manual review); watch-list drops to 0.673 (narrative format);
  retrieval-proxy evidence is weak (mean sim 0.409); the trained model's
  best win rate is 0.4375, **below** the 0.8 target; the held-out **model**
  evaluation is blocked on an inference path (see "Model training").
