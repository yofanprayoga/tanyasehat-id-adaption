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

- [x] QC rounds 1–5 complete (EVAL.md, RUNS.md, held-out evals, file
      verification, secret scan — all in repo). Ronde 5: fresh-clone
      gitleaks verification, Adaption run evidence, urgency error
      analysis, not-for-emergency-triage disclaimer.
- [x] **v3 dataset complete** (QC ronde 4): 1,106 rows, mean 776 chars,
      0% markdown, sha256 `288c62cc…`. Built from v2 (1,147) by normalizing
      to seed style + Adapt v3 (12 credits, output `a895dda6-…`,
      quality 5.0 → 8.3, +66%) + guardrail v4.2. Independent check:
      urgency 213/213, disclaimer 1106/1106, 0 real drug dosages.
- [x] **Held-out CPU model evaluation — RUN, After WINS on v3** (Qwen2.5-0.5B-
      Instruct LoRA r=16, 3 epochs, 3 seeds, $0, 2026-12-01): ROUGE-L After
      mean 0.2774 vs Before 0.2055 (+0.0719, all 3 seeds above Before's CI);
      disclaimer 0.746 vs 0.175; care level 0.85 vs 0.675. **Caveat:
      urgency still ~0** (0/15, 1/15, 0/15) — the model cannot be trusted
      for emergency triage; full analysis in `evaluation/EVAL.md` §9.
      The 35B eval stays blocked (no hosted inference for the fine-tuned
      model; 35B base cannot run on this VM; HF base gated). Option D
      (support question) drafted, **menunggu dikirim Fan**; option B
      (rented GPU) proposal ready for ACC (`evaluation/OPTION_B_PROPOSAL.md`);
      option C (submit without eval) rejected by QC. See README
      "Model training". **v5 update (2026-12-04): CPU eval re-run
      MAX_LEN=1024 (0/147 truncated) — After LOSES on v5 (ROUGE-L
      0.0892 vs Before 0.2055); the MAX_LEN=512 truncation hypothesis
      was FALSIFIED (EVAL.md §12.4). Ablasi inference 2026-12-05
      (EVAL.md §12.5, 0 kredit, tanpa retrain): cap 320 token saja
      memulihkan ROUGE-L ke 0.1052; wrapper klinis deterministik saat
      inference memulihkan ROUGE-L ke 0.2697, disclaimer 0.75, care
      0.9875, faktualitas 0.8542, urgensi mentah 11/45, Indonesian
      1.0 — mismatch distribusi prompt adalah penyebab DOMINAN, cap
      180 sekunder. Angka wrapped adalah angka DENGAN intervensi
      inference (bukan transfer mentah) dan wajib dilaporkan beserta
      kondisinya. The honest finding is recorded, not hidden; the
      Adaption 9.5 dataset score stands separately.**
- [x] **Training run complete** (owner-launched via web app, 190 credits,
      balance 696 → 684 after Adapt v3): AutoScientist run `018bc465`,
      Qwen3.6 35B A3B LoRA r=8, succeeded 3/3, best win rate 0.4375
      (target 0.8 NOT reached); artifact downloaded + verified
      (`evaluation/trained_model_018bc465.bin`).
- [x] Secret scan clean (after the incident + purge — see below):
      `.gitignore` blocks `.env`, `*.env`, and ALL `evaluation/gitleaks_*`
      files; `.env` never committed; gitleaks 8.30.1 on a **fresh clone**
      (28 commits) = **0 findings** (git history) + **0 findings**
      (worktree + fresh-clone detect, re-verified 2026-12-03). `git check-ignore -v .env` → `.gitignore:2:*.env`.
      Exact-string check of the current key across the full history diff
      (48 MB): NOT FOUND. The one gitleaks file ever in history
      (`evaluation/gitleaks_staged_v3.json` at d85f4af) is a 3-byte empty
      report (0 findings). Evidence: `evaluation/SECRET_SCAN.md`.
      **Incident (2026-12-01, disclosed + fixed):** the round-2 gitleaks
      worktree report embedded the real Adaption API key and was committed
      (5 commits). The repo was never pushed, so exposure was local-only.
      Purged from history via filter-branch + gc; verified 0 occurrences;
      gitleaks reports now git-ignored. **Key rotation recommended**
      (owner's hands, Adaption dashboard) — do NOT use the old key for
      new runs after push.
- [x] **Repo pushed to GitHub** (2026-12-03 18:22 WIB): https://github.com/yofanprayoga/tanyasehat-id-adaption (public, branch main), HEAD `a2202d7` verified live on GitHub (commit hash matches local; no `.env` in remote tree; README served). See `PUSH_INSTRUCTIONS.md`.
- [ ] **QC Claude/Jon declares the pushed repo passes.** Do NOT submit
      before this.

## What the link covers (Hackyard requirements)

| requirement | where in the repo |
|---|---|
| Original dataset (147 rows + 80 held-out) | `datasets/original_dataset.jsonl`, `datasets/held_out_eval.jsonl` |
| Improved dataset (**1,148 rows, v5, current final, 9.5 Grade A**) | `datasets/improved_dataset_v5.jsonl` (v3 1,106-row file kept as `datasets/improved_dataset_v3.jsonl`; v2 1,147-row file kept as `datasets/improved_dataset_v2.jsonl`; v1 347-row file kept as `datasets/improved_dataset.jsonl`) |
| Before/after evaluation results | `evaluation/EVAL.md` (§9 = v3 CPU eval, §12.1 = v5 CPU eval MAX_LEN=512, §12.4 = v5 re-run MAX_LEN=1024 ablation — 512 hypothesis FALSIFIED, §12.5 = ablasi inference cap 320 + wrapper klinis — mismatch DOMINANT; §8 = manual rubric; + `evaluation/independent_eval_v3.json`, `evaluation/cpu_eval_v3_report.json`, `evaluation/cpu_eval_v5_1024/cpu_eval_v5_1024_report.json`, `evaluation/cpu_eval_v5_1024_320tok/cpu_eval_v5_1024_320tok_report.json`, `evaluation/cpu_eval_v5_1024_320tok_wrapped/cpu_eval_v5_1024_320tok_wrapped_report.json`) |
| Adaption quality scores (Before vs After) | `evaluation/adaption_eval_adapt.json` (7.0→7.3), `evaluation/adaption_eval_invent.json` (8.0→8.1), `evaluation/adaption_eval_phase2_adapt.json` (8.0→8.1), `evaluation/adaption_eval_v3_adapt.json` (5.0→8.3) |
| Run notes (IDs, configs, credits, official scores) | `evaluation/RUNS.md` |
| README (what it is, how to reproduce, limitations) | `README.md` (incl. not-for-emergency-triage disclaimer at the top) |
| Demo | `demo/index.html` + `demo/demo_data.json` (regenerated from v3, verified 8/8; disclaimer box; screenshot `evaluation/demo_v3_final_screenshot.png`) |
| Data sources & licences | `datasets/DATA_SOURCES.md`, `datasets/DATASET.md` |
| Model details | **trained** — AutoScientist run `018bc465` (Qwen3.6 35B A3B, LoRA r=8/α=8, 1 epoch, 2× H100), best win rate 0.4375 (target 0.8 not reached); artifact `evaluation/trained_model_018bc465.bin`; raw API response `evaluation/training_run_raw.json`; full record in `evaluation/RUNS.md` (Run 9) and README "Model training". **v5 training** — AutoScientist run `f202d114` (domain 9.000/general 0, effective 10.148), best win rate **0.3351** (1/3 iterations, early stop, target 0.8 not reached); artifact `evaluation/trained_model_f202d114.bin`; full record in `evaluation/EVAL.md` §12.2. **Held-out model eval:** CPU version RUN (After wins on v3); **on v5 After LOSES on raw prompts — ROUGE-L 0.0892 vs Before 0.2055 (MAX_LEN=1024, 0 truncation; the MAX_LEN=512 truncation hypothesis was FALSIFIED, EVAL.md §12.4); with a deterministic clinical wrapper at inference (EVAL.md §12.5, 0 credits, no retrain) After recovers to ROUGE-L 0.2697, disclaimer 0.75, care 0.9875, factuality 0.8542, raw urgency 11/45, Indonesian 1.0 — prompt-distribution mismatch is the DOMINANT cause, the 180-token cap secondary (cap 320 alone: ROUGE-L 0.1052). The wrapped number is WITH an inference intervention, not raw transfer, and must be reported with its condition**; 35B eval BLOCKED (see limitations). |

## Honest limitations to state in the submission (do not hide)

1. **The model trained on this dataset cannot be trusted for emergency
   triage.** On the frozen 80-question held-out set, the Qwen2.5-0.5B
   model directed red-flag emergencies to IGD in 0/15, 1/15, 0/15 across
   three seeds on v3 — it says "see a doctor soon / go to a puskesmas"
   instead of "go to the emergency room / call 119". **On v5 raw
   prompts it is worse: 0/45 raw urgency, and the model generates
   incoherent text on short held-out prompts (English openings,
   hallucinated terms). A MAX_LEN=1024 re-run (0/147 training rows
   truncated) proves this is NOT caused by training truncation
   (EVAL.md §12.4). Inference ablations 2026-12-05 (EVAL.md §12.5,
   0 credits, no retrain) prove the DOMINANT cause is a
   train/test prompt-distribution mismatch (v5 training prompts
   average 540 characters vs ~83 for held-out), with the 180-token
   generation cap as a secondary contributor (73–78/80 v5 answers
   hit it; the disclaimer sits at 81% of v5 answers): raising the
   cap to 320 alone only recovers ROUGE-L to 0.1052, but a
   deterministic clinical wrapper at inference (held-out prompt used
   verbatim as the chief complaint, no invented clinical facts,
   held-out file unchanged) recovers ROUGE-L to 0.2697, disclaimer
   0.75, care 0.9875, factuality 0.8542, raw urgency 11/45,
   Indonesian 1.0. The wrapped number is WITH an inference
   intervention, not raw transfer — report both numbers with their
   conditions.** The dataset itself is correct
   (every red-flag row directs to IGD), but the model does not reliably
   reproduce that directive. Full analysis in `evaluation/EVAL.md`
   §9, §12.4, and §12.5. The README and the demo carry an explicit
   not-for-emergency-triage disclaimer.
2. The held-out model evaluation is at **small scale** (0.5B, 147-row
   training sample, 3 epochs) — it does not settle the 35B question. The
   platform's own built-in evaluation says the trained 35B model won only
   **43.75%** of head-to-head comparisons against the base (target 0.8
   not reached).
3. The post-guardrail safety scores of 1.000 are **partly circular**
   (same regex family patches and measures); broken by the independent
   check (`scripts/check_independent.py`) + a manual 20-row review.
4. Watch-list was 0.673 on v2 (structural, narrative format); on v3 it
   is back to 1.000 because the seed-style format restores the watch-list
   patterns.
5. One known regression is documented in EVAL.md §3f (meditation answer
   loses the "heart disease → see a doctor" advice).
6. Known false positives of the strict dosage check: coffee "240 ml" and
   baby-milk/fluid volumes (e.g. "500ml sehari") — volumes, not dosages.
