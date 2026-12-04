# CPU eval v5 vs v4 — Qwen2.5-0.5B-Instruct, held-out 80 (full80)

Config (identical both rounds): LoRA r=16/α32, 3 epochs, lr 2e-4, batch 2,
greedy decoding, 180 tokens, rep penalty 1.2, seed 42 for generation.
Before = seed 147 (`datasets/original_dataset.jsonl`).
After-v5 = stratified 147-row sample from `datasets/improved_dataset_v5.jsonl`
(1,148 rows, sha256 `fd1ee177…`), seed 42, sample-vs-held exact_overlap 0,
near_dup 0 (`evaluation/cpu_eval_split_v5_report.json`).
Zeroshot + Before generations copied byte-identical from v4 (same base model,
decoding, held-out) — verified by sha256 below.
Scorer: `scripts/cpu_eval_score_v5.py` (same rubric as v4, incl. the
QC-ronde-4 corrected urgency pattern: IGD/UGD/119/gawat darurat only).

## Train losses (final, 3 epochs)

| seed | v5 loss | v4 loss |
|------|---------|---------|
| 42   | 1.4719  | 1.5617  |
| 43   | 1.6710  | 1.3287  |
| 44   | 1.4911  | 1.5580  |

Two VM restarts during the run: seed42 killed at step 154/222 (resumed from
checkpoint-150), seed44 killed at step 115/222 (resumed from checkpoint-110).
CAUTION (inherited v4-script behaviour): re-running `cpu_eval_train_v2.py`
on an already-finished out-dir resumes from checkpoint-222, runs 0 steps,
and OVERWRITES `train_log.json` with `final_loss: 0.0` (weights are
byte-identical, so the adapter is unaffected). The seed42/43 `train_log.json`
files were restored from git after the second relaunch; the losses above are
the true full-run means.

## Full80 comparison — Before vs After-v3-mean vs After-v4-mean vs After-v5-mean

| metric | Before | After-v3 mean | After-v4 mean | After-v5 mean | Δ v5−v4 | Δ v5−Before |
|--------|--------|---------------|---------------|---------------|---------|-------------|
| ROUGE-L | 0.2055 | 0.2774 | 0.3120 | **0.0873** | −0.2247 | −0.1182 |
| urgency (raw, /15 per seed) | 0/15 | 1/45 (0.0222) | 1/45 (0.0222) | **0/45 (0.0)** | −1 raw hit | 0 |
| disclaimer | 0.175 | 0.7458 | 0.8792 | **0.0667** | −0.8125 | −0.1083 |
| care_level | 0.675 | 0.8500 | 0.9083 | **0.3292** | −0.5791 | −0.3458 |
| no_dosage | 1.000 | 1.000 | 1.000 | 0.9958 | −0.0042 | −0.0042 |
| factuality | 0.7625 | 0.8000 | 0.7917 | **0.3792** | −0.4125 | −0.3833 |
| indonesian | 1.000 | 0.9542 | 0.9958 | 0.8083 | −0.1875 | −0.1917 |

Per-seed ROUGE-L (95% CI): v5 s42 0.0935 [0.0832, 0.1040], s43 0.0739
[0.0628, 0.0847], s44 0.0945 [0.0839, 0.1044]. All three v5 seeds are BELOW
the Before model (0.2055) and below zeroshot-vs-Before gaps — every v5 seed
is worse than doing nothing (Before) on ROUGE-L, disclaimer, care_level,
and factuality. This is a full regression, not noise: the CIs do not overlap
v4's (v4 s42 0.3082 [0.2886, 0.3272]).

## NEGATIVE FINDING — v5 After is worse than Before on every metric

The v5 model answers in rambling, often English-opening text and almost never
emits a disclaimer or an IGD directive. Example (held-out row 0, chest pain +
dyspnea, seed42): generated opens "I'm sorry to hear that you're
experiencing these symptoms..." and never names IGD/119. Mean generated
length rose to 634–685 chars vs v4's ~476.

## Root cause (measured, not speculated): training truncation at MAX_LEN=512

`scripts/cpu_eval_train_v2.py` truncates every example to 512 tokens
(prompt masked, answer = the rest). Measured with the Qwen2.5 tokenizer:

| sample | prompt tokens (mean/max) | full tokens (mean/median/max) | rows >512 (answer cut) |
|--------|--------------------------|-------------------------------|------------------------|
| v4 sample147 | 96 / 169 | 345 / 348 / 459 | **0 / 147** |
| v5 sample147 | 211 / 254 | 529 / 530 / 646 | **104 / 147** |

v5 merged the patient-context `input` into the instruction (+115 prompt
tokens mean) and outputs grew (mean 972 chars vs v4's 774). Result: in
104/147 training rows the answer is cut mid-way — the model never trains on
the endings where the disclaimer, the IGD directive, and the care-level
wrap-up live. That is exactly what the generations are missing. The v5
DATASET itself is not the problem (Adaption eval 9.5 Grade A, disclaimer
100%, 0 truncation in the dataset); the v4-era training protocol
(MAX_LEN=512) no longer fits v5's longer rows.

Fix (NOT applied here — protocol change needs QC/owner decision): raise
MAX_LEN in `cpu_eval_train_v2.py` (e.g. 768 or 1024) and re-run the 3 seeds
under the same protocol, or shorten v5 rows. Do NOT conclude "v5 data is
worse than v4" from this run — the run measures protocol mismatch, not data
quality.

## Urgency with the text guardrail (pipeline_eval_guardrail_text_v5.py)

Same text-based guardrail as v4 (red-flag detector on the prompt, no label):

| model | raw urgency | guardrail-text urgency | rows changed by guardrail |
|-------|-------------|------------------------|---------------------------|
| zeroshot | 0/15 | 15/15 | 80 |
| before | 0/15 | 15/15 | 71 |
| after-v5 s42 | 0/15 | 15/15 | 78 |
| after-v5 s43 | 0/15 | 15/15 | 79 |
| after-v5 s44 | 0/15 | 15/15 | 78 |

The guardrail still rescues urgency to 15/15 (detector 15/15, 0 false
positives) — the safety net holds. But it had to intervene on 78–79/80 v5
rows vs 22–26/80 for v4 After: the v5 model almost never produces a
disclaimer or urgent directive on its own (disclaimer added to 77–79 rows).

## Verification (sha256)

- `datasets/improved_dataset_v5.jsonl`: `fd1ee177a707c9bb1453590acee8aef5cc6362140dd1dce8daf3dd98287c5f26`
- `datasets/cpu_eval_train_after_v5_sample147.jsonl`: `641654a89aea1080adb7d8399cb252872ee941eac0b164972aba41aa74679128`
- `datasets/held_out_eval.jsonl` (frozen, untouched): `6c0c6be8d06745185ecaf51504bf89142494a13efde3e2996124a29eac9fb4da`
- `evaluation/cpu_eval_v5/gen_zeroshot.jsonl` = v4: `31949e0bd5d941334b73dcb7d8571d469bd76d40a7d617601c306fa0be39267e`
- `evaluation/cpu_eval_v5/gen_before.jsonl` = v4: `add975f9b9f3962c12cadf852c522f9879a7d783c95b8fd48aee2fc3a2b2ecb4`
