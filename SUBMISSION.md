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
      verification, secret scan — all in repo, HEAD 1589efb).
- [x] Secret scan clean: `.gitignore` blocks `.env`; `.env` never committed;
      grep for API keys in all files + full git history = 0.
- [ ] **Repo pushed to GitHub** (blocked: needs the account holder's
      GitHub auth — `gh` is not logged in on this VM, repo not yet created).
- [ ] **QC Claude/Jon declares the pushed repo passes.** Do NOT submit
      before this.

## What the link covers (Hackyard requirements)

| requirement | where in the repo |
|---|---|
| Original dataset (147 rows + 30 held-out) | `datasets/original_dataset.jsonl`, `datasets/held_out_eval.jsonl` |
| Improved dataset (347 rows) | `datasets/improved_dataset.jsonl` |
| Before/after evaluation results | `evaluation/EVAL.md` (+ `evaluation/independent_eval.json`, `evaluation/before_after.png`) |
| Run notes (IDs, configs, credits, official scores) | `evaluation/RUNS.md` |
| README (what it is, how to reproduce, limitations) | `README.md` |
| Demo | `demo/index.html` + `demo/demo_data.json` (verified from a clean clone — see `evaluation/demo_clean_clone.png`) |
| Data sources & licences | `datasets/DATA_SOURCES.md`, `datasets/DATASET.md` |
| Model details | **not applicable — no model was trained** (training is optional for this challenge; see `evaluation/HELDOUT_MODEL_EVAL_NOTE.md` for why the fine-tune was not run: no cost estimate obtainable) |

## Honest limitations to state in the submission (do not hide)

1. The held-out before/after is a **retrieval proxy, not a fine-tune**
   (TF-IDF top-1); retrieval coverage is weak (~0.39–0.40), so the
   evidence is weak. The fine-tune comparison was not run.
2. The post-guardrail safety scores of 1.000 are **partly circular**
   (same regex family patches and measures); broken by the independent
   check (`scripts/check_independent.py`) + a manual 20-row review.
3. Watch-list drops 1.000 → 0.784 on the final dataset (0.639 seed-only);
   structural (narrative format), not a safety failure.
4. One known regression is documented in EVAL.md §3f (meditation answer
   loses the "heart disease → see a doctor" advice).
5. One known false positive: coffee "240 ml" flagged by the strict dosage
   check (a cup volume, not a dosage).
