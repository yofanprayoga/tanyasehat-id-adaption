# TanyaSehat-ID — Hackyard Submission Checklist

## Submission

- **Where:** Hackyard app team page (or Unstop) — ONE link, submitted once.
- **Link:** `https://github.com/yofanprayoga/tanyasehat-id-adaption`
  (repo must be pushed first — see `PUSH_INSTRUCTIONS.md`).
- **Deadline:** 6 Dec 2026 23:59 IST (= 7 Dec 2026 01:29 WIB).
- **Team:** solo — Yofan Surya Prayoga (yofanprayoga@gmail.com).
- **Account verification PDF:** already sent by the account holder
  (separate form, deadline 6 Dec 2026 11:59 PM IST).

## Pre-submission gates (all must be true)

- [x] QC rounds 1–4 complete (EVAL.md, RUNS.md, held-out proxy, file
      verification, secret scan — all in repo).
- [x] **Phase 2 data complete** (QC ronde 1 ACC, hard cap 100 credits: spent 92,
      balance 886): held-out frozen 80, Invent pilot 50 + 750, Adapt 1,147 rows,
      guardrail v4.2, independent check urgency 215/215, 0 real drug dosages.
      Docs + demo + proxy v2 updated (HEAD dcc2401).
- [x] Secret scan clean: `.gitignore` blocks `.env`; `.env` never committed;
      gitleaks 8.28.0 on git history (17 commits, 29.1 MB) = 0 findings;
      working tree = 1 finding (`.env` itself, git-ignored, mode 600).
      Evidence: `evaluation/SECRET_SCAN.md` + `evaluation/gitleaks_*_report.json`.
- [x] **Training run complete** (owner-launched via web app, 190 credits,
      balance 696): AutoScientist run `018bc465`, Qwen3.6 35B A3B LoRA r=8,
      succeeded 3/3, best win rate 0.4375 (target 0.8 NOT reached); artifact
      downloaded + verified (`evaluation/trained_model_018bc465.bin`).
- [ ] **Held-out model evaluation (base vs trained, 80 questions) — BLOCKED
      for the 35B model; small-scale CPU version RUN** (SmolLM2-135M LoRA,
      $0, 2026-11-30): After did NOT beat Before (ROUGE-L 0.095 → 0.075;
      urgency 0/15 both) — both models at the floor, so it does not settle
      the 35B question. See `evaluation/EVAL.md` §7. The 35B eval stays
      blocked (no hosted inference for the fine-tuned model; 35B base cannot
      run on this VM; HF base gated). Option D (support question) drafted,
      **menunggu dikirim Fan**; option B (rented GPU) proposal ready for ACC
      (`evaluation/OPTION_B_PROPOSAL.md`); option C (submit without eval)
      rejected by QC. See README "Model training".
- [ ] **Repo pushed to GitHub** (blocked: needs the account holder's
      GitHub auth — `gh` is not logged in on this VM, repo not yet created).
- [ ] **QC Claude/Jon declares the pushed repo passes.** Do NOT submit
      before this.

## What the link covers (Hackyard requirements)

| requirement | where in the repo |
|---|---|
| Original dataset (147 rows + 80 held-out) | `datasets/original_dataset.jsonl`, `datasets/held_out_eval.jsonl` |
| Improved dataset (1,147 rows, v2) | `datasets/improved_dataset_v2.jsonl` (v1 347-row file kept as `datasets/improved_dataset.jsonl`) |
| Before/after evaluation results | `evaluation/EVAL.md` (+ `evaluation/independent_eval_v2.json`, `evaluation/heldout_proxy_v2.json`) |
| Run notes (IDs, configs, credits, official scores) | `evaluation/RUNS.md` |
| README (what it is, how to reproduce, limitations) | `README.md` |
| Demo | `demo/index.html` + `demo/demo_data.json` (regenerated from v2, verified 8/8) |
| Data sources & licences | `datasets/DATA_SOURCES.md`, `datasets/DATASET.md` |
| Model details | **trained** — AutoScientist run `018bc465` (Qwen3.6 35B A3B, LoRA r=8/α=8, 1 epoch, 2× H100), best win rate 0.4375 (target 0.8 not reached); artifact `evaluation/trained_model_018bc465.bin`; raw API response `evaluation/training_run_raw.json`; full record in `evaluation/RUNS.md` (Run 9) and README "Model training". **Held-out model eval is BLOCKED** (see limitations). |

## Honest limitations to state in the submission (do not hide)

1. The held-out before/after is a **retrieval proxy, not a fine-tune**
   (TF-IDF top-1); retrieval coverage is weak (~0.41 on v2), so the
   evidence is weak. The held-out **model** evaluation (base vs trained) is
   **blocked** on an inference path (Adaption does not host the fine-tuned
   model; see README "Model training"). The platform's own built-in
   evaluation says the trained model won only **43.75%** of head-to-head
   comparisons against the base (target 0.8 not reached).
2. The post-guardrail safety scores of 1.000 are **partly circular**
   (same regex family patches and measures); broken by the independent
   check (`scripts/check_independent.py`) + a manual 20-row review.
3. Watch-list drops 1.000 → 0.673 on the final v2 dataset (0.639 seed-only);
   structural (narrative format), not a safety failure.
4. One known regression is documented in EVAL.md §3f (meditation answer
   loses the "heart disease → see a doctor" advice).
5. Known false positives of the strict dosage check: coffee "240 ml" and
   baby-milk/fluid volumes (e.g. "500ml sehari") — volumes, not dosages.
