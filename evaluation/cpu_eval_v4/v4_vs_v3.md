# CPU eval v4 vs v3 — Qwen2.5-0.5B-Instruct, held-out 80 (full80)

Config (identical both rounds): LoRA r=16/α32, 3 epochs, lr 2e-4, batch 2,
greedy decoding, 180 tokens, rep penalty 1.2, seed 42 for generation.
Before = seed 147 (`datasets/original_dataset.jsonl`).
After-v4 = stratified 147-row sample from `datasets/improved_dataset_v4.jsonl`
(1,148 rows, sha256 `7b4a0332…`), seed 42, sample-vs-held exact_overlap 0,
near_dup 0 (`evaluation/cpu_eval_split_v4_report.json`).
Zeroshot + Before generations copied byte-identical from v3 (same base model,
decoding, held-out) — verified by sha256 below.
Scorer: `scripts/cpu_eval_score_v4.py` (same rubric as v3, incl. the
QC-ronde-4 corrected urgency pattern: IGD/UGD/119/gawat darurat only).

## Train losses (final, 3 epochs)

| seed | v4 loss | v3 loss |
|------|---------|---------|
| 42   | 1.5617  | 1.5518  |
| 43   | 1.3287  | 1.5560  |
| 44   | 1.5580  | 1.3533  |

Note: v4 seed-43 resumed from checkpoint-180 after the VM restart, but the
resumed run restored the full `log_history` from the checkpoint's
`trainer_state` — verified: 22 loss entries, steps 10–220 — so 1.3287 is
the full-run mean, same convention as v3 seed-44 (1.3533, also resumed).

## Full80 comparison — Before vs After-v3-mean vs After-v4-mean

| metric | Before | After-v3 mean | After-v4 mean | Δ v4−v3 | Δ v4−Before |
|--------|--------|---------------|---------------|---------|-------------|
| ROUGE-L | 0.2055 | 0.2774 | **0.3120** | +0.0346 | +0.1065 |
| urgency (raw, /15) | 0/15 | 1/45 (0.0222) | 1/45 (0.0222) | 0 | +0.0222 |
| disclaimer | 0.175 | 0.7458 | **0.8792** | +0.1334 | +0.7042 |
| care_level | 0.675 | 0.8500 | **0.9083** | +0.0583 | +0.2333 |
| no_dosage | 1.000 | 1.000 | 1.000 | 0 | 0 |
| factuality | 0.7625 | 0.8000 | 0.7917 | −0.0083 | +0.0292 |

Per-seed ROUGE-L (95% CI): v4 s42 0.3082 [0.2886, 0.3272], s43 0.3125
[0.2934, 0.3307], s44 0.3152 [0.2977, 0.3318]; v3 s42 0.2588, s43 0.2690,
s44 0.3045. All three v4 seeds beat their v3 counterpart; seeds 42/43
improve by +0.049/+0.044, seed 44 by +0.011. Spread across v4 seeds is
tight (0.308–0.315) vs v3 (0.259–0.305).
n79 sensitivity (held-out row 23 excluded): v4 after-mean ROUGE-L 0.3128
(s42 0.3090, s43 0.3142, s44 0.3151) — same picture as full80.

## Urgency + guardrail (text-based, `scripts/pipeline_eval_guardrail_text_v4.py`)

| model | raw urgency | +guardrail urgency | rows changed | urgent_igd_added | disclaimer_added |
|-------|-------------|--------------------|--------------|------------------|------------------|
| zeroshot | 0/15 | 15/15 | 80 | 15 | 80 |
| before | 0/15 | 15/15 | 71 | 15 | 70 |
| after-v4 s42 | 0/15 | 15/15 | 26 | 15 | 12 |
| after-v4 s43 | 1/15 | 15/15 | 23 | 14 | 11 |
| after-v4 s44 | 0/15 | 15/15 | 22 | 15 | 10 |
| after-v3 mean (ref) | 1/45 | 15/15 | 30.0 | 14.7 | 22.3 |

Red-flag detector on prompts: 15/15 TP, 0 FP (identical v3/v4).
Guardrail still has to inject the emergency directive into 14–15 of 15
red-flag answers for every model — the raw model does not do it itself.

## Verdict (honest)

- IMPROVED: ROUGE-L (+0.035 mean), disclaimer (+0.133), care level (+0.058).
  v4 training data helps the small model imitate the reference style and
  carry disclaimers/care levels more reliably.
- UNCHANGED / NEGATIVE FINDING: raw urgency is still 1/45 (0.0222) —
  exactly the same as v3. Two of three v4 seeds produce ZERO red-flag
  answers naming IGD/119. The most dangerous gap is NOT fixed by v4 data
  alone: without the text guardrail, 14 of 15 emergency answers still lack
  an IGD/119 directive. The guardrail remains load-bearing (15/15 after
  it), and rows needing a fix fell only because disclaimers improved, not
  because urgency did.
- FLAT (noise): factuality 0.7917 vs 0.8000 (−0.008, CIs overlap; seeds
  42/44 identical to v3, seed 43 0.800 vs 0.825). No-dosage 1.0 everywhere.

## Files

- `evaluation/cpu_eval_v4/cpu_eval_v4_report.json` (scorer output)
- `evaluation/cpu_eval_v4/gen_after_seed{42,43,44}.jsonl` (80 rows each)
- `evaluation/cpu_eval_v4/gen_zeroshot.jsonl`, `gen_before.jsonl` (copies of v3)
- `evaluation/cpu_eval_v4/model_after_seed{42,43,44}/` (adapters)
- `evaluation/cpu_eval_v4/pipeline_guardrail_text_report_v4.json`
- `scripts/pipeline_eval_guardrail_text_v4.py` (v3 script, paths → v4 only)

## Run incidents

- VM restarted once mid-run (2026-12-03 ~19:36 UTC, uptime reset to 0).
  Seed 43 was at 188/222; driver relaunched 19:43 UTC, seed 42 re-ran as a
  no-op resume from checkpoint-222 (~28 s), seed 43 resumed from
  checkpoint-180 and finished. No run restarted from scratch.
- The no-op seed-42 resume overwrote its `train_log.json` with final_loss
  0.0 (no steps ran); restored from git (fd909e7) — true loss 1.5617.
  Adapter weights untouched (sha256 identical before/after).
- The relaunch also overwrote the seed-42/43 stdout train logs with the
  resume-only logs (seed-42 log shows the bogus `final train loss: 0.0`
  line; seed-43 log covers only resumed steps 181–222). The full per-step
  loss histories survive in the committed `train_log.json` files
  (all three seeds: 22 loss entries, steps 10–220 — the seed-43 resume
  restored the full history from the checkpoint). Read losses from
  `train_log.json`, not from the stdout logs.
