# Held-out model evaluation — what it would take (NOT run, NOT estimated yet)

## The question

Do models trained on `improved_dataset.jsonl` (347 rows) answer the 30
held-out questions better than models trained on `original_dataset.jsonl`
(147 rows)? The rule-based before/after metrics in `EVAL.md` measure the
*datasets*, not model generalisation. This note is the plan for measuring
generalisation, if QC wants it.

## What it would require

1. **Two training runs** (AutoScientist, `client.autoscientist.create`):
   - Run A: train on `original_dataset.jsonl` (147 rows).
   - Run B: train on `improved_dataset.jsonl` (347 rows).
   - Same base model, same method (SFT), same hyperparams, so the only
     difference is the training data.
2. **Held-out inference:** ask both trained models the 30 questions in
   `datasets/held_out_eval.jsonl`.
3. **Score both answer sets** with `scripts/evaluate_independent.py` (same
   rule-based metrics) + human review of a sample.
4. The delta on held-out is the generalisation claim.

## Cost — UNKNOWN, and why

- The AutoScientist `create` API has **no `estimate` parameter** — calling
  it starts a paid run. There is no free quote endpoint.
- `autoscientist.list_models` returns model IDs, sizes, methods and training
  types, but **no pricing/credit field**.
- Therefore no cost estimate can be produced from the API alone. Getting one
  requires either asking Adaption support/docs for AutoScientist pricing, or
  starting a run and reading its (already-incurred) cost — which is exactly
  what QC forbade ("kirim estimate dulu" before any paid run).

## Cheapest plausible configuration (if QC approves seeking an estimate)

- Smallest base model with SFT + LoRA: `Qwen/Qwen3.5-2B` (2B parameters).
- `training_method="instruction"`, `data_format="instruction"`,
  `column_mapping={"prompt": "instruction", "completion": "output"}`.
- No augmentation rows (augmentation targets ~20,000 domain rows and is
  likely the expensive part — skip it for a comparison run).
- Two runs (original vs improved) on the same model/config.

## Recommendation

Training is **optional** for this challenge (Hackyard rules: "training a
model (AutoScientist) is OPTIONAL"). The dataset + before/after evaluation +
demo already satisfy the submission requirements (original + improved
datasets, before/after evaluation, README, demo). The held-out model
evaluation would strengthen the "improvement" claim but is not required,
and its cost cannot be estimated from the API. Do not start it without an
explicit cost estimate from Adaption and QC approval.
