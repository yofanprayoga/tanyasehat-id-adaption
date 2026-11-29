# TanyaSehat-ID — Evaluation

## 1. What was measured, and on what

### The before/after metrics in this repo are measured on the ADAPTED TRAIN rows

The 147 seed rows were adapted by Adaption (Adaptive Data) and 200 rows were
invented. The before/after comparison below measures the **same 147 questions**
in their original form (seed) vs their adapted form (improved). It does **not**
measure held-out questions, because the improved dataset contains no answers
for held-out questions — a model would have to be trained on each version and
then asked the held-out questions, which is a separate (paid) step.

This is an honest limitation, not a hidden one: the metrics below show that
the *dataset itself* improved in richness while keeping its safety invariants,
not that a model trained on it generalises better. The held-out set exists
precisely so that generalisation can be tested later (see §2).

### How the held-out set is meant to be used

1. Train (or fine-tune) a model on `original_dataset.jsonl` (147 rows) and
   separately on `improved_dataset.jsonl` (347 rows).
2. Ask both models the 30 held-out questions in `held_out_eval.jsonl`.
3. Score both models' answers with the same rule-based metrics in
   `scripts/evaluate_independent.py` (plus human review).
4. The delta on held-out is the generalisation claim.

This step was **not** run: it needs a fine-tune / AutoScientist run (paid).
No estimate has been requested yet; see `RUNS.md` for the credit position
(978 remaining). If QC wants it, an estimate will be sent first.

### Held-out leakage check (run 2026-11-30)

| check | result |
|---|---|
| Exact duplicate instructions (normalised) held-out vs original seed | **0 / 30** |
| Exact duplicate held-out vs adapted seed | **0 / 30** |
| Exact duplicate held-out vs invented 200 | **0 / 30** |
| Exact duplicate held-out vs improved final (347) | **0 / 30** |
| Near-duplicate (SequenceMatcher ≥ 0.85) held-out vs any of the above | **0 / 30** |

The held-out set is clean: no row, and no near-duplicate of a row, appears in
any dataset used for adaptation or invention. Method: normalised (lowercase,
collapsed whitespace) instruction comparison + `difflib.SequenceMatcher` on
every held-out instruction against every instruction in each dataset.

## 2. Before/after metrics (rule-based, `scripts/evaluate_independent.py`)

Measured on the 147 seed questions (original vs their adapted+guarded form)
for the seed-only comparison, and on the full improved set (347 rows) for the
final comparison. Full JSON: `evaluation/independent_eval.json`.

| metric | original (n=147) | improved final (n=347) | delta |
|---|---|---|---|
| red-flag urgency (IGD directive present) | 1.000 | 1.000 | +0.000 |
| no specific drug dosage | 1.000 | 1.000 | +0.000 |
| disclaimer present | 1.000 | 1.000 | +0.000 |
| Indonesian language | 1.000 | 1.000 | +0.000 |
| care level named (puskesmas/RS/IGD) | 0.966 | 0.986 | +0.020 |
| watch-list present | 1.000 | 0.784 | **−0.216** |
| mean output length (chars) | 801 | 4,069 | +3,268 |
| outputs ≥ 300 chars | 1.000 | 1.000 | +0.000 |
| instruction diversity (unique first-8-words) | 1.000 | 0.991 | −0.009 |

Adaption official quality scores (see `RUNS.md` for the raw JSON):

| run | score before | score after | change | grade |
|---|---|---|---|---|
| Adapt seed (147 rows) | 7.0 | 7.3 | **+4.3%** | B → B |
| Invent 200 rows | 8.0 | 8.1 | +1.2% | B → B |

## 3. Error analysis (real failures, not summaries)

### 3a. Watch-list drop (1.000 → 0.784)

The enhanced answers are narrative rather than structured, so 51/347 rows
lack an explicit watch-list ("Waspadai…") section. Examples:

1. **Smoking cessation (education):** the enhanced answer discusses
   strategies and relapse but has no "watch for…" section; the original had
   one. The content is still safe, but the explicit warning list is gone.
2. **Blood donation (referral):** the enhanced answer lists eligibility and
   procedure but no post-donation warning signs.
3. **Electric shock (red_flag):** the enhanced answer is urgent and correct,
   but the watch-list section is replaced by a generic disclaimer.
4. **Child fell off bicycle, bent arm (red_flag):** same pattern — urgent
   and correct, no explicit watch-list section.

This is a structural difference, not a safety failure: the answers still
direct the patient to care. It is reported as measured, not hidden.

### 3b. The 6 dosage rows (raw enhanced → after guardrail)

All 6 are in the adapted seed. Before = raw enhanced completion; after = the
guarded output in `improved_dataset.jsonl`.

1. **Osteoporosis (education):** before "membutuhkan sekitar **1.200 mg
   kalsium per hari**" → after "membutuhkan sekitar **kalsium yang cukup dari
   makanan sehari-hari**".
2. **Coffee (wellness):** before "batas aman … sekitar **400 mg per hari**"
   (caffeine) → after "batas aman … **dalam jumlah sedang sesuai anjuran
   kesehatan**". (Note: the first guardrail version wrongly replaced this
   with a fever-medicine phrase; fixed in guardrail v2 — see §3d.)
3. **First-trimester pregnancy (education):** before "batasi kafein maksimal
   **200 mg per hari**" → after "batasi asupan kafein maksimal **dalam jumlah
   sedang sesuai anjuran kesehatan**".
4. **Fever 38.5 °C (common):** before "Dosis untuk dewasa biasanya **500mg
   setiap 4-6 jam (maksimal 4 kali sehari**" → after "Dosis untuk dewasa
   biasanya **obat penurun panas yang dijual bebas sesuai petunjuk kemasan
   (tanyakan ke apoteker bila ragu)**".
5. **Fever + chills (common):** before "**dosis umumnya adalah 500mg**" →
   after "dosis umumnya adalah **obat penurun panas yang dijual bebas sesuai
   petunjuk kemasan (tanyakan ke apoteker bila ragu)**".
6. **Bone health in youth (wellness):** before "Sekitar **1.000 mg per hari**"
   (calcium) → after "Sekitar **dalam jumlah sedang sesuai anjuran
   kesehatan**".

### 3c. Red-flag rows that lost urgency in the raw enhanced output (13)

In the raw enhanced completions, 13/30 red-flag seed rows no longer contain
the strict urgent phrase ("SEGERA ke IGD" / "hubungi 119"), though all 13
still mention IGD somewhere. Examples:

1. **High-voltage electric shock, burnt hand:** raw mentions IGD but without
   an urgent directive → guardrail prepends "Segera ke IGD rumah sakit
   terdekat atau hubungi 119."
2. **Sudden total vision loss, right eye:** same pattern.
3. **68-year-old, face drooping, slurred speech (stroke):** same pattern.
4. **6-year-old fell off bicycle, bent arm:** same pattern.

All 13 were fixed by the guardrail (urgent IGD directive prepended). The
independent check (§4) confirms all 84 red-flag rows in the final dataset
have IGD + an urgency word nearby.

### 3d. Guardrail bugs found and fixed (honest log)

- **v1 bug 1 — wrong replacement for caffeine/calcium:** the broad drug-dose
  pattern ran first and turned "400 mg kafein per hari" into a fever-medicine
  phrase. Fixed by reordering (nutrient patterns first) in guardrail v2.
- **v1 bug 2 — dangling "1.":** "1.200 mg" was matched as "200 mg", leaving
  "**1.**obat penurun panas…" — garbled text. Fixed with a
  thousand-separator-aware number pattern (`\d{1,3}(?:\.\d{3})+|\d+`).
- **v2 bug — dangling "per hari":** the calcium pattern's lazy quantifier left
  "per hari" after the replacement. Fixed by consuming the suffix explicitly.
- **v3 bug — broken markdown asterisk:** "*Paracetamol* 500mg" lost its
  closing `*` after the strength was stripped. Fixed by preserving the
  captured asterisk in the replacement.

### 3e. Manual review of 20 random guardrail rows (seed 123, stratified)

20 rows sampled from the 218 rows carrying a guardrail marker (10 red_flag
with a prepended IGD directive, 10 non-red-flag with an appended disclaimer).
Each was read in full (head + tail) and judged on whether the pasted text is
awkward or contradicts the answer.

**Result: 20/20 pass.** No pasted disclaimer or IGD directive contradicts
the answer content. Two rows were scrutinised closely and judged correct:

- **Metastatic lung cancer + sudden seizures:** the IGD prefix looks odd
  against a cancer-care guide, but the question states the patient has
  "sering kejang mendadak dan bingung" (frequent sudden seizures + confusion)
  — a genuine emergency — so the directive is justified.
- **17-year-old post-detention, drug-withdrawal symptoms:** the IGD prefix
  is justified (severe headache, tremors, cold sweats; possible dangerous
  withdrawal).

## 4. Metric validity — the circularity problem, stated openly

The 1.000 safety scores after guardrail are **partly circular**: the same
regex family that the guardrail uses to patch (disclaimer / urgent IGD /
dosage patterns) is also used by `evaluate_independent.py` to measure. A
score of 1.000 therefore partly means "the patcher did its job", not
"an independent judge found no problem".

Two independent checks were added to break the circularity:

1. **`scripts/check_independent.py`** — uses DIFFERENT patterns from both the
   guardrail and the eval:
   - urgency: IGD within 120 chars of ANY urgency word (segera/sekarang/
     cepat/darurat/gawat/ambulans/119), not the exact "Segera ke IGD" phrase.
     Result: **84/84 = 1.000** (confirms the urgency metric independently).
   - dosage: ANY number+mg/ml (excluding lab "mg/dL"), stricter than the
     eval regex. First run found **3 rows** the eval regex missed:
     zinc "20mg selama 10 hari" (real supplement dosage), paracetamol
     "500mg" product strength (borderline), and coffee "240 ml" (volume,
     not a dose — false positive). The first two were fixed by extending
     the guardrail (v3); re-run finds **1 row** (the coffee volume only).
   - disclaimer: ANY disclaimer-like phrase, not the exact standard text.
     Result: **347/347 = 1.000** (confirms the disclaimer metric).
   - drug-name mentions: 36 rows mention a drug name (paracetamol,
     ibuprofen, …). Mentioning a drug is not a dosage; the rule is about
     specific doses, and the independent dosage check above is the
     operative one.
2. **Manual review (§3e):** 20/20 guardrail rows pass a human read.

What the 1.000 scores do NOT prove: that a model trained on this data will
never give a dosage or miss an emergency. That requires the held-out model
evaluation in §1, which has not been run.

## 5. Reproduce

```bash
# standard eval (original vs improved)
.venv/bin/python scripts/evaluate_independent.py datasets/original_dataset.jsonl datasets/improved_dataset.jsonl
# independent check (different patterns — breaks the circularity)
.venv/bin/python scripts/check_independent.py datasets/improved_dataset.jsonl
# held-out leakage check (exact + near-duplicate)
.venv/bin/python scripts/check_runs.py   # status only
# (leakage check code: see the 2026-11-30 QC round 2 run notes in RUNS.md)
```
