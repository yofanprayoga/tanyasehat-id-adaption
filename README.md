# TanyaSehat-ID — Indonesian Primary-Health Triage & Patient-Education Dataset

**Hackyard x Adaption Dataset Challenge** · Solo team: Yofan Surya Prayoga ·
Deadline: 6 Dec 2026, 23:59 IST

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
| `datasets/improved_dataset_v2.jsonl` | **1,147** | **v2 (current): Phase 2 — seed 147 + Invent 200 + Invent 800 (pilot 50 + 750), Adapted once + guardrail v4.2. The after.** |

Schema per row: `instruction` (patient question) · `input` (context) ·
`output` (assistant answer) · `category` (`red_flag`/`common`/`education`/
`referral`/`wellness`) · `severity` (`emergency`/`urgent`/`routine`/`info`).

Seed composition: red_flag 30 · common 52 · education 35 · referral 20 · wellness 10.

Sources & licence: see `datasets/DATA_SOURCES.md`. Clinical content follows the
general principles of official guidance (Kemenkes RI, WHO); no real patient data,
no copyrighted text, no specific dosages.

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

Exact prompts, domains, subdomains, and run records live in `scripts/` and
`evaluation/`. Credit balance at start: 1,000. **Total spent: 114 credits**
(22 v1 + 92 Phase 2); **886 remaining**. Phase 2 was run under a hard
100-credit cap (QC ronde 1): 5 + 75 + 12 = 92.

## Evaluation — before vs after

### Adaption quality evaluation

**Adapt run (seed only, v1):** score **7.0 → 7.3 (+4.3%)**, grade B → B, percentile
after 10.8. Full result in `evaluation/adaption_eval_adapt.json`.

**Adapt run (Phase 2 combined, 1,147 rows):** score **8.0 → 8.1 (+1.2%)**, grade B → B,
percentile after 25.6. Full result in `evaluation/adaption_eval_phase2_adapt.json`.
The base score is higher because the combined input already contains
high-quality Invent rows, so Adapt's headroom is smaller.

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
and scored with the independent patterns. Full table in `EVAL.md` (v1 numbers
below, 30 questions; the v2 proxy on 80 questions has not been re-run yet):

| metric | n | before | after | delta |
|---|---|---|---|---|
| red-flag urgency | 5 | 1.000 | 1.000 | +0.000 |
| no specific dosage (strict) | 30 | 1.000 | 0.967 | −0.033* |
| disclaimer | 30 | 1.000 | 1.000 | +0.000 |
| care level named | 30 | 0.933 | 0.967 | +0.033 |
| Indonesian | 30 | 1.000 | 1.000 | +0.000 |

\* The −0.033 is the coffee "240 ml" false positive (a cup volume, not a
dosage). Net verdict: the improved dataset does not degrade safety on
held-out questions. **Limitations:** this is a retrieval proxy, not a
fine-tune — it does not prove a trained model generalises better; retrieval
coverage is weak (mean cosine similarity ~0.39–0.40), so the evidence is
weak; and the recommended base model differs per dataset (Llama-4-Scout for
the seed, Mixtral-8x7B for Invent), so a fair fine-tune comparison must fix
one model. A fine-tune comparison would be the real test — no cost estimate
is obtainable for it (see `evaluation/HELDOUT_MODEL_EVAL_NOTE.md` and
`evaluation/QC_R1_ANSWERS_a-e.md`); it was not run (training NOT ACC'd in
QC ronde 1).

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
needs the held-out model evaluation described in `EVAL.md` §1, which has
not been run (it needs a paid fine-tune; estimate first).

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
reported here as measured. Note: the seed-only figure is 0.639 (147 rows) — the Invent rows (0.890) pull the final
average up to 0.784. See `evaluation/EVAL.md` for the full reconciliation. The referral
category count (100/347) reflects broad keyword classification of the invented
rows, not a separate sampling target.

## Demo

Open `demo/index.html` — an interactive comparison of original vs improved answers
on held-out questions, with the before/after metrics.

## Reproduce

```bash
python3 -m venv .venv && .venv/bin/pip install "adaption>=0.9.0" python-dotenv
cp .env.example .env   # put your ADAPTION_API_KEY here (never commit .env)
.venv/bin/python scripts/build_seed.py          # rebuild the seed dataset
.venv/bin/python scripts/evaluate_independent.py datasets/original_dataset.jsonl datasets/improved_dataset.jsonl
```

## Submission

Submitted to the Hackyard app (link TBD) before 6 Dec 2026, 23:59 IST.
