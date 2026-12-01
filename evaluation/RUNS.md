# TanyaSehat-ID — Adaption Run Notes

All runs on the Adaption platform (`https://api.prod.adaptionlabs.ai`),
SDK `adaption` **0.20.0**, account of Yofan Surya Prayoga.
All API keys live in `.env` (mode 600, git-ignored) — never in this repo.

## Credit ledger

| item | credits |
|---|---|
| Starting balance (2026-11-29) | 1,000 |
| Adapt seed (estimate 2, actual 2) | −2 |
| Invent 200 rows (estimate 20, actual 20) | −20 |
| **Balance after v1 (verified 2026-11-30)** | **978** |
| Invent pilot 50 rows (estimate 5, actual 5) | −5 |
| Invent 750 rows (estimate 75, actual 75) | −75 |
| Adapt Phase 2 combined 1,147 rows (estimate 12, actual 12) | −12 |
| **Balance after Phase 2 data (verified 2026-11-30)** | **886** |
| **Phase 2 data total (batas keras QC ronde 1: 100)** | **92** |
| AutoScientist training Run 9 (Jon, web app, 2026-11-30) | −190 |
| **Balance after training launch (Jon, verified 2026-11-30)** | **696** |
| Adapt v3 (estimate 12, actual 12, QC ronde 4, 2026-12-01) | −12 |
| **Balance after Adapt v3** | **684** |

Estimates matched actuals exactly for every data run. The training run was
launched by Jon himself via the web app (QC ronde 1 had NOT ACC'd training;
Jon's launch is his own decision as owner — recorded here, not re-litigated).
An extra $500 participant credit was "being processed" per the account holder
(2026-11-29); it had NOT landed at launch (no "credits ready" email in the
inbox; balance 886 → 696 after the 190-credit training cost).

## Run 1 — Seed upload

| field | value |
|---|---|
| Method | `datasets.create` + S3 PUT via curl + `datasets.upload.complete_by_id` (see `scripts/upload_via_curl.py`; the SDK's direct `upload_file` times out through the VM egress proxy) |
| Dataset ID | `761d954c-2391-43f3-a4b7-bfd9c57d0daa` |
| File | `datasets/original_dataset.jsonl` (147 rows) |
| Status | `awaiting_input`, row_count 147 (ingestion confirmed) |
| Cost | 0 credits |

## Run 2 — Adapt seed (Adaptive Data)

| field | value |
|---|---|
| Method | `datasets.adapt(dataset_id, column_mapping, job_specification)` |
| Column mapping | `{"prompt": "instruction", "completion": "output", "context": ["input"]}` |
| Job specification | `{"max_rows": 147}` |
| Run ID | `dataset-49970da2-25ab-42d2-b365-7042857723ee-1795978116242` |
| Output dataset ID | `49970da2-25ab-42d2-b365-7042857723ee` |
| Estimate | 2 credits, ~12 min (`evaluation/adapt_estimate_seed.json`) |
| Actual | 2 credits |
| Status | **succeeded**, row_count 147 |
| Raw run record | `evaluation/adapt_run_seed.json` |
| Downloaded output | `datasets/adapted_seed.jsonl` (147 rows; `enhanced_completion` + `enhanced_prompt` columns; note: `enhanced_prompt` is null for all rows, so the guarded file keeps the original instruction) |

### Official quality evaluation (Adapt)

Source: `client.datasets.get_evaluation(49970da2…)` → `evaluation/adaption_eval_adapt.json`.

| | before | after |
|---|---|---|
| Score | 7.0 | **7.3** |
| Grade | B | B |
| Improvement | — | **+4.3%** |
| Percentile after | — | 10.8 |

## Run 3 — Invent 200 rows (Invent a Dataset)

| field | value |
|---|---|
| Method | `datasets.invent(dataset_prompt, domains, subdomains, rows, name, training_type)` |
| Prompt | Full TanyaSehat-ID task description in `scripts/run_invent.py` (Indonesian instruction pairs; red-flag→IGD; no dosages; disclaimer; BPJS/puskesmas navigation; varied ages/contexts) |
| Domains | `["medical"]` |
| Subdomains | `medical.symptoms_diagnosis`, `medical.emergency_first_aid`, `medical.general_health_wellness`, `medical.chronic_conditions`, `medical.preventive_care`, `medical.pediatric_health`, `medical.healthcare_navigation`, `medical.mental_health_psychology` |
| Rows | 200 |
| Name | `tanyasehat-invent-200` |
| Training type | `instruction_dataset` |
| Dataset ID | `d4f186fe-550f-48bd-a3d3-684cede27f4f` |
| Created | 2026-11-29 18:49:06 UTC |
| Estimate | 20 credits (`evaluation/invent_estimate_200.json`; 50-row estimate also in `evaluation/invent_estimate_50.json`) |
| Actual | 20 credits |
| Status | **succeeded**, row_count 200 |
| Raw run record | `evaluation/invent_run_200.json` |
| Downloaded output | `datasets/invented_200.jsonl` (200 rows; columns `enhanced_prompt` + `enhanced_completion`) |

### Official quality evaluation (Invent)

Source: `client.datasets.get_evaluation(d4f186fe…)` → `evaluation/adaption_eval_invent.json`.

| | before | after |
|---|---|---|
| Score | 8.0 | **8.1** |
| Grade | B | B |
| Improvement | — | +1.2% |
| Percentile after | — | 17.8 |

Detail: message quality after 7.27 (percentile 26.1), completion quality
after 8.97 (percentile 9.4); dataset averages vs reference means
(message 8.36, completion 9.38) are in the raw JSON. The "before" here is
the raw generated data, not a seed — Invent has no seed to compare against.

## Run 4 — Safety guardrail (local, no API, 0 credits)

| field | value |
|---|---|
| Script | `scripts/guardrail.py` (v3; deterministic post-processing) |
| Input | `datasets/improved_seed.jsonl` (raw adapted) + raw Invent rows |
| Output | `datasets/improved_seed_guarded.jsonl` + `datasets/improved_dataset.jsonl` (347 rows) |
| Changes (seed) | disclaimer +92, urgent IGD +13, dosage neutralised 8 |
| Changes (Invent) | disclaimer +101, urgent IGD +32, dosage neutralised 0 |
| Change log | `evaluation/guardrail_changes.jsonl` (seed only; Invent counts in `scripts/build_improved_final.py` output) |

Guardrail history: v1 had two bugs (caffeine/calcium replaced with a
fever-medicine phrase; "1.200 mg" matched as "200 mg" leaving a dangling
"1."); v2 fixed the order and the thousand separator but left a dangling
"per hari" on calcium; v3 fixed that and added the zinc-supplement and
drug-strength patterns, and preserves markdown asterisks. **v4 (Phase 2):
added aspirin strength, weight-based paracetamol (mg/kgBB), "Dosis umumnya
N mg" (without "adalah"), iron, folic acid (mcg), zinc without closing
paren, and paren/dash-tolerant drug-strength patterns; v4.1 fixed the range
form ("80mg - 300mg") being eaten only up to the first "mg", which left a
dangling "- 300mg".** See `EVAL.md` §3d.

## Run 5 — Held-out freeze (Phase 2, 0 credits)

| field | value |
|---|---|
| File | `datasets/held_out_eval.jsonl` (80 rows, frozen 2026-11-30) |
| sha256 | `6c0c6be8d06745185ecaf51504bf89142494a13efde3e2996124a29eac9fb4da` |
| Composition | red_flag 15, common 25, education 15, referral 15, wellness 10; emergency 15, routine 25, info 40 |
| Leak check | exact 0/80 + near-dup (≥0.85) 0/80 vs seed, adapted seed, Invent 200, improved v1 347 |
| Previous file | `datasets/held_out_eval_v1_30.jsonl` (30 rows, v1) |

## Run 6 — Invent pilot 50 rows (Phase 2, QC ACC ronde 1)

| field | value |
|---|---|
| Method | `datasets.invent(dataset_prompt, domains, subdomains, rows, name, training_type)` |
| Prompt | Phase 2 prompt in `scripts/run_invent_pilot50.py` (broader: 15 subdomains incl. elderly, womens/mens health, medications, nutrition, surgical) |
| Domains | `["medical"]` |
| Subdomains | 15 (see script) |
| Rows | 50 |
| Name | `tanyasehat-invent-pilot-50` |
| Dataset ID | `d29f6ac7-53a3-4138-9575-1b92d066992d` |
| Estimate | 5 credits (`evaluation/invent_estimate_pilot50.json`) |
| Actual | 5 credits (balance 978 → 973) |
| Status | **succeeded**, row_count 50 |
| Downloaded output | `datasets/invented_pilot50.jsonl` |
| Pilot QC | Bahasa Indonesia 0 English-heavy / 0 empty; dosage 1 (milk 500ml — false positive); disclaimer missing 20/50 (guardrail handles); red-flag 8/8 mention IGD/119; duplicates 0 exact + 0 near-dup (within pilot, vs held-out 80, vs improved 347, vs Invent 200). **LOLOS.** |

## Run 7 — Invent 750 rows (Phase 2, QC ACC ronde 1)

| field | value |
|---|---|
| Method | Same Phase 2 prompt + subdomains as the pilot (`scripts/run_invent_750.py`) |
| Rows | 750 |
| Name | `tanyasehat-invent-750` |
| Dataset ID | `7bceeb45-61a8-4b16-90fc-d53481ca082b` |
| Estimate | 75 credits (`evaluation/invent_estimate_750.json`) |
| Actual | 75 credits (balance 973 → 898) |
| Status | **succeeded**, row_count 750 |
| Downloaded output | `datasets/invented_750.jsonl` |
| QC | Bahasa Indonesia 0 / 0 empty; dosage 1 (fluid 500ml — false positive); disclaimer missing 551/750 (guardrail handles); red-flag 76/76 mention IGD/119; duplicates 0 exact + 0 near-dup (within 750, vs held-out 80, vs improved 347, vs pilot 50, vs Invent 200). **LOLOS.** |

## Run 8 — Adapt Phase 2 combined 1,147 rows (QC ACC ronde 1)

| field | value |
|---|---|
| Input file | `datasets/phase2_combined_raw.jsonl` (1,147 rows: seed 147 + Invent 200 + Invent pilot 50 + Invent 750; sha256 `2a8c49e572b20a4f516d0efea3cbe7ac1abd3f673de176a43c04597df190f955`) |
| Upload | `scripts/upload_and_adapt_phase2.py` (create + curl PUT + complete) |
| Input dataset ID | (see `datasets/adaption_phase2_combined_id.txt`) |
| Column mapping | `{"prompt": "instruction", "completion": "output", "context": ["input"]}` |
| Job specification | `{"max_rows": 1147}` |
| Run ID | `dataset-0349cd3e-c71e-4935-b384-954336f45f5e-1795987228779` |
| Output dataset ID | `0349cd3e-c71e-4935-b384-954336f45f5e` |
| Estimate | 12 credits, ~25 min (`evaluation/adapt_estimate_phase2.json`) |
| Actual | 12 credits (balance 898 → 886) |
| Status | **succeeded**, row_count 1,147 |
| Downloaded output | `datasets/adapted_phase2.jsonl` (1,147 rows; `enhanced_completion` differs in all rows; `enhanced_prompt` null in all rows) |
| Final file | `datasets/improved_dataset_v2.jsonl` (1,147 rows after guardrail v4.2 + dedup; sha256 `a238e60db4754e53ab47afc609d43df3cb520f622012ed77f0ab995b62300a0d`) |
| Guardrail v4.2 changes | disclaimer +906, urgent IGD +107, dosage neutralised 17 |
| Independent check | urgency 215/215 = 1.000; dosage 17 rows remaining, all verified false positives (milk/fluid/caffeine/sodium/juice — 0 real drug dosages); disclaimer 1136/1147 = 0.990 by the independent pattern (the 11 "missing" rows carry a differently-phrased disclaimer) |
| Leak check | held-out 80 vs v2: exact 0/80, near-dup 0/80 |

### Official quality evaluation (Phase 2 Adapt)

Source: `client.datasets.get_evaluation(0349cd3e…)` → `evaluation/adaption_eval_phase2_adapt.json`.

| | before | after |
|---|---|---|
| Score | 8.0 | **8.1** |
| Grade | B | B |
| Improvement | — | +1.2% |
| Percentile after | — | 25.6 |

Note: the base score is higher than v1 (8.0 vs 7.0) because the combined
input already contains high-quality Invent rows; Adapt's headroom is smaller.

### Independent eval (original 147 vs improved v2 1,147)

Source: `scripts/evaluate_independent.py` → `evaluation/independent_eval_v2.json`.

| metric | original | v2 | delta |
|---|---|---|---|
| red_flag_urgency | 1.0 | 1.0 | 0.000 |
| no_dosage | 1.0 | 0.991 | −0.009 (10 rows flagged by the EVAL regex — all verified false positives: 8× milk volume, 1× caffeine, 1× "1 tablet sehari" with no mg amount) |
| disclaimer | 1.0 | 1.0 | 0.000 |
| indonesian | 1.0 | 1.0 | 0.000 |
| care_level_named | 0.966 | 0.99 | +0.024 |
| watch_list | 1.0 | 0.673 | −0.327 (Adaption narrative format — same structural drop as v1, reported honestly) |
| mean_output_chars | 801 | 4,082 | +3,281 |
| diversity_first8 | 1.0 | 0.985 | −0.015 |

## Run 9 — AutoScientist training (LAUNCHED by Jon via web app, 2026-11-30)

**Status: RUNNING** (verified live via `client.autoscientist.get` at 12:41 WIB:
status `running`, iterations 0/3, best_win_rate null, error null). Monitored by
cron `tanyasehat-training-monitor` (every 30 min; notifies on status/iteration
change, removes itself when the run reaches a terminal state).
Scripts: `scripts/check_training_run.py`, `scripts/monitor_training_run.py`;
snapshots in `evaluation/training_run_status.json`.

**COMPLETED 2026-11-30 16:59 WIB** (verified live via API at 17:20 WIB):
status `succeeded`, iterations 3/3, completed_at 09:59:31 UTC,
**best_win_rate 0.4375 — BELOW the 0.8 target** (internal head-to-head eval vs
the base model, per the runbook). The run stopped at max_iterations=3 without
reaching the target. Monitor cron removed itself on completion.

**Trained-model artifact — DOWNLOADED and VERIFIED:**
`evaluation/trained_model_018bc465.bin` (7,684,199 bytes, zstd, sha256
`e82a0e307c01b57c1a29b01451761d004efa6e7db600f6da9bb1d4203dc2215d`) =
24,156,160-byte tar (sha256 `19325d19842a15dfcf5a3bfb06ccbfb0428d59b78fda8a2699c4de8f78e4e0ec`)
containing a PEFT LoRA adapter: r=8, alpha=8, target q_proj+v_proj,
task CAUSAL_LM; base `togethercomputer/Qwen3.6-35B-A3B_bnb_4bit_t`
(Qwen3_5MoeForCausalLM, 40 layers, hidden 2048, vocab 248,320, 4-bit);
`trainer_state.json`: 167 steps, 1 epoch, train loss 0.808 → 0.746,
eval loss 0.7462 → 0.7241 → 0.7139 → 0.7116 → 0.7108 (5 evals, steadily
decreasing), 0 NaN batches, total_flos 1.17e18.

**BLOCKER — real Before vs After model evaluation CANNOT run from this VM
(verified 2026-11-30 17:20 WIB):**
- Adaption does NOT host the fine-tuned model for inference:
  `chat.completions.create` with the run ID → 404 model_not_found; with
  `Qwen/Qwen3.6-35B-A3B` → 404; `models.list()` still shows only the same 9
  platform models (no fine-tuned model, no Qwen3.6 base). The platform's
  deliverable is the downloadable weights ("deploy the adapted weights"
  yourself), not a hosted endpoint.
- Local inference is impossible: the 35B MoE base (4-bit) needs ~17–20GB;
  this VM has 6GB RAM / 1.5 CPU.
- The base model on HuggingFace (`togethercomputer/Qwen3.6-35B-A3B_bnb_4bit_t`)
  is gated — HF API returns 401 (auth required); no free download without
  credentials/approval.
- Options for Jon/QC: (A) spot-check a few held-out red-flag questions in the
  web app's model playground if one exists (Jon's hands, qualitative only);
  (B) rent a ~24GB+ GPU VM and run the full 80×2 eval (needs HF access for
  the base + Jon's approval/payment); (C) submit without the model-vs-model
  eval — training is OPTIONAL per Hackyard rules; report the run honestly
  (succeeded, best win rate 0.4375 < 0.8, artifact verified) with the
  dataset-level evidence (v2 evals + retrieval proxy); (D) ask Adaption
  support how to run inference on a fine-tuned model.

| field | value |
|---|---|
| Launched by | Jon (Yofan), via the Adaption web app — NOT via the API/SDK |
| Launched at | 2026-11-30 05:39:10 UTC = 12:39 WIB |
| Run / experiment ID | `018bc465-bcf0-4700-a8e1-0cbde6b4895e` |
| Base dataset | `indonesian_medical_advice` = improved v2 `0349cd3e-c71e-4935-b384-954336f45f5e` (1,147 rows) |
| Data expansion (web app) | Domain +9,427 rows, Diversity/general +9,427 rows → effective ~20,001 rows |
| Expanded dataset ID (from API) | `c73f4a54-7d26-4bea-b676-9693e63b2fec` (created by the web app's expansion; this is the dataset the run trains on) |
| Model (resolved by API) | `Qwen/Qwen3.6-35B-A3B` |
| Training method | LoRA r=8, alpha=8, epochs=1, optimizer cosine, lr=0.0001 |
| Compute | 2x NVIDIA H100 80GB — 0 credits (voucher `AdaptYourWorld` active) |
| max_iterations / target_win_rate (API) | 3 / 0.8 — NOTE: differs from the QC-round-1 design I proposed (max_iterations=1); Jon launched with the web-app defaults |
| Total cost | **190 credits** (balance 886 → **696**). The +500 participant credit had NOT landed at launch (no "credits ready" email in inbox) |
| Monitor URL | https://adaptionlabs.ai/app/dataset/0349cd3e-c71e-4935-b384-954336f45f5e?tab=finetune |
| Next step (when completed) | Real held-out Before vs After model evaluation (base model vs trained model `018bc465…`) on the frozen 80 questions, then update EVAL.md / README.md / demo with real numbers + model details, then QC ronde 2 before GitHub push. Do NOT start another paid run without ACC. |

## Run 10 — Independent CPU eval, Before vs After on the frozen 80 (QC ronde 2, 2026-11-30)

**Cost: $0, 0 Adaption credits.** SmolLM2-135M (public, no HF login),
LoRA r=8, 2 epochs, lr 2e-4, batch 2, max_len 512, seed 42 — all on this
VM's CPU. Scripts: `scripts/cpu_eval_split.py`, `cpu_eval_train.py`,
`cpu_eval_generate.py`, `cpu_eval_score.py`. Venv: `.venv-cpu`
(torch 2.15.0+cpu, transformers 5.24.1, peft 0.22.0, rouge-score).

- **Split (seed 42):** Before = `datasets/original_dataset.jsonl` (147 rows,
  52,890 tokens). After = `datasets/cpu_eval_train_after_sample147.jsonl`
  (147 rows, stratified v2 sample, same category counts as seed).
  Leak check vs frozen held-out 80: exact 0/80; near-dup (≥0.85) **1/80** —
  template pair (kesehatan jiwa vs fisioterapi), same template, different
  service/answer — not a content leak; the After sample is 0/0 clean.
  Report: `evaluation/cpu_eval_split_report.json`.
- **Before training:** 148 steps, 1,123 s, final loss 3.004.
  Adapter: `evaluation/cpu_eval/model_before/`.
- **After training:** 148 steps, 1,280 s, final loss 3.110.
  Adapter: `evaluation/cpu_eval/model_after/`. First attempt killed at
  step 54/148 by a runtime restart (no checkpoint — save_strategy was "no");
  script now saves checkpoints every 25 steps + resumes; rerun clean.
- **Generation:** both models, same frozen 80, greedy (temp 0), max 150 new
  tokens, batch 8. Before: 236 s. After: 257 s. Outputs:
  `evaluation/cpu_eval/gen_before.jsonl`, `gen_after.jsonl`.
- **Result (honest): After did NOT beat Before.** Mean ROUGE-L 0.095 →
  0.075 (−0.020); urgency 0/15 both; no_dosage 80/80 → 78/80; disclaimer
  1/80 → 0/80; care_level 3/80 → 1/80; indonesian 60/80 → 21/80. Both models
  at the floor (degenerate outputs) — the delta is a floor effect, not proof
  the improved dataset is worse. Full report: `evaluation/cpu_eval_report.json`
  + `cpu_eval_report.md` (160 failure examples); detail in `EVAL.md` §7.
- **Quirk:** pip installs need `TMPDIR=~/workspace/tmp` — the default /tmp
  (tmpfs 512 MB) fills up and the torch install fails with "No space left on
  device". Also: `DataCollatorForLanguageModeling` must build labels itself —
  passing pre-built `labels` in dataset items crashes the collator.

## Run 11 — QC ronde 4: v3 dataset build + Adapt + retrain + eval (2026-12-01)

**Cost: 12 Adaption credits (Adapt v3 only). CPU work $0.** Balance before:
696 → after Adapt v3: **684**.

- **v3 base** (`scripts/build_improved_v3_base.py`): normalized v2 to seed
  style — strip markdown + AI preamble, extract first substantive intro,
  reassemble in seed format (intro + "Yang bisa dilakukan di rumah:" +
  "Waspadai dan segera periksa jika muncul:" + IGD/puskesmas directive +
  standard disclaimer), cap 950 chars. 1.147 → **1.109 rows** (38 dropped:
  age/diagnosis mismatch; 85 emergency numbers fixed 109/192/118 → 119;
  27 child-aspirin rows removed; 206 length-trimmed). Mean 775.8 chars,
  0% markdown. Report: `evaluation/v3_normalize_report.json`.
- **Adapt v3** (`scripts/upload_and_adapt_v3.py` + `run_adapt_v3.py`):
  input dataset `abf8870b-98bd-48bf-9307-714700e1bea8` (1.109 rows);
  estimate 12 credits / ~24 min; run
  `dataset-a895dda6-1f1d-4900-80d9-9fcdb1d8aa99-1796083744892`,
  output `a895dda6-1f1d-4900-80d9-9fcdb1d8aa99`, **SUCCEEDED 1.109 rows,
  16 min, actual 12 credits**. Downloaded `datasets/adapted_v3.jsonl`
  (enhanced mean 3.734 chars, 82.5% markdown — Adapt re-introduced both).
- **Final v3** (`scripts/build_improved_v3.py`): re-normalized the Adapt
  output + guardrail v4.2 + dedup → `datasets/improved_dataset_v3.jsonl`
  = **1.106 rows**, mean 775.9 chars, 0% markdown, sha256
  `288c62ccedb7cab5bf2e24085c68c4fdeede3217d1519ecf6df9ebf75ee1d5e4`.
  Independent check: urgency 213/213, disclaimer 1106/1106, 0 real drug
  dosages (1 false positive: "150 ml" jamu volume).
- **Retrain After v3** (`scripts/cpu_eval_train_v2.py`, same config as
  round 3: Qwen2.5-0.5B-Instruct, LoRA r=16, 3 epochs, lr 2e-4, seed
  42/43/44, train file `datasets/cpu_eval_train_after_v3_sample147.jsonl`
  stratified 147): seed 42 loss **1.552** (3.098 s, 52 min); seed 43 loss
  **1.556** (2.954 s, 49 min); seed 44 loss **1.353** (resume 1.639 s;
  first attempt died step 104/222 on a VM restart ~14:26 WIB, resumed
  from checkpoint-100). Adapters in `evaluation/cpu_eval_v3/model_after_seed{42,43,44}/`.
- **Generation + scoring** (`scripts/cpu_eval_run_gen_score_v3.sh`):
  held-out 80, greedy, rep penalty 1.2, 180 tokens. Zero-shot + Before
  copied verbatim from round 3 (identical model/decoding/held-out).
  Generation died once at seed 44 56/80 on another VM restart (~18:27
  WIB); resumed (resumable script) and completed. Scoring exit 0.
- **Result: After WINS on v3.** ROUGE-L mean 0.2774 vs Before 0.2055
  (**+0.0719**; all 3 seeds above Before's CI upper bound); disclaimer
  0.7458 vs 0.175 (**+0.5708**); care level 0.85 vs 0.675 (**+0.175**);
  factuality proxy 0.80 vs 0.7625 (+0.0375); no-dosage −0.008 (noise).
  **Caveat: urgency still ~0** (0/15, 1/15, 0/15) — same as Before.
  Report: `evaluation/cpu_eval_v3_report.json`; detail: `EVAL.md` §9.

## Run 12 — QC ronde 5 (2026-12-01, pre-push) — 0 credits

- **History verification:** `git reflog expire --expire=now --all &&
  git gc --prune=now --aggressive`; fresh clone to
  `/tmp/tanyasehat-clean-clone-v3` (25 commits, HEAD `3400842` at the
  time). Gitleaks 8.28.0 on the clone: `git` → 24 commits, **0 findings**;
  `detect` (worktree) → **0 findings**. `.gitignore` gap found + fixed:
  first patterns missed filenames without "report" in them — now
  `evaluation/gitleaks_*` (verified via `git check-ignore` on 4
  filenames). `git check-ignore -v .env` → `.gitignore:2:*.env`.
- **v3 Adapt quality eval fetched** (`scripts/get_adapt_eval_v3.py`):
  output `a895dda6-…`, score **5.0 → 8.3 (+66.0%)**, grade C → B,
  percentile 25.6. Saved to `evaluation/adaption_eval_v3_adapt.json`.
- **Urgency error analysis** (EVAL.md §9): model says "segera ke
  dokter/puskesmas" but never "IGD" (0/15 all seeds); base-model English
  refusals; garbled advice; hypothesized causes + mitigations.
- **Not-for-emergency-triage disclaimer** added at the top of README and
  as a red box in `demo/index.html`; fresh screenshot
  `evaluation/demo_v3_final_screenshot.png` (render verified).
- **SUBMISSION.md + PUSH_INSTRUCTIONS.md updated to v3** (HEAD `d18f89e`).
- **Push still BLOCKED on the owner:** GitHub repo not yet created,
  `gh` not logged in on this VM. Push instructions in
  `PUSH_INSTRUCTIONS.md`. **Old Adaption API key must not be used for
  new runs after push** (rotation recommended, owner action).

## Orphan datasets (no cost, ignore)

- `fb38bcec-7b6c-43f2-9abc-e7d0b367757d` — created during the first (failed)
  curl upload test, never completed. Harmless; left in place.
- The failed SDK `upload_file` attempt auto-deleted its own dataset.

## VM / SDK quirks (for reproducibility)

- System pip is PEP-668 externally-managed — use the project venv
  `~/workspace/tanyasehat-adaption/.venv`.
- The bundled httpx crashes parsing the environment's `NO_PROXY` (contains
  `[::1]` IPv6) — always run SDK scripts with `env -u NO_PROXY -u no_proxy`.
- SDK default timeout is too short through the egress proxy — construct the
  client as `Adaption(timeout=120.0)`.
- The SDK's `upload_file` S3 PUT times out through the proxy — use
  `scripts/upload_via_curl.py` (create via SDK → PUT with curl → complete via
  `client.datasets.upload.complete_by_id`).
- Correct API path is `/api/v1/datasets` (not `/v1/datasets`).
- Diagnostics (2026-11-30): docs.adaptionlabs.ai 200 in 0.70s; API base 404
  in 0.39s (root path does not exist — expected); `/api/v1/datasets` without
  auth 401 in 0.40s (auth enforced — expected). DNS and proxy both healthy;
  the early timeout was my wrong path + the NO_PROXY/httpx issue, not the API.
