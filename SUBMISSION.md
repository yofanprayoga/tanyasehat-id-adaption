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
      grep for API keys in all files + full git history = 0. (Re-run before push.)
- [ ] **Repo pushed to GitHub** (blocked: needs the account holder's
      GitHub auth — `gh` is not logged in on this VM, repo not yet created).
- [ ] **QC Claude/Jon declares the pushed repo passes.** Do NOT submit
      before this.
- [ ] **Training decision:** AutoScientist training NOT ACC'd in QC ronde 1
      (cap 400 without a visible price was rejected). If QC ACCs it later,
      the model details section below must be updated; otherwise the
      submission states no model was trained (training is optional).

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
| Model details | **not applicable — no model was trained** (training is optional for this challenge; see `evaluation/QC_R1_ANSWERS_a-e.md` for the benchmark design, the credit-cap question, and why no training cost estimate is obtainable) |

## Honest limitations to state in the submission (do not hide)

1. The held-out before/after is a **retrieval proxy, not a fine-tune**
   (TF-IDF top-1); retrieval coverage is weak (~0.41 on v2), so the
   evidence is weak. The fine-tune comparison was not run (training not ACC'd).
2. The post-guardrail safety scores of 1.000 are **partly circular**
   (same regex family patches and measures); broken by the independent
   check (`scripts/check_independent.py`) + a manual 20-row review.
3. Watch-list drops 1.000 → 0.673 on the final v2 dataset (0.639 seed-only);
   structural (narrative format), not a safety failure.
4. One known regression is documented in EVAL.md §3f (meditation answer
   loses the "heart disease → see a doctor" advice).
5. Known false positives of the strict dosage check: coffee "240 ml" and
   baby-milk/fluid volumes (e.g. "500ml sehari") — volumes, not dosages.
