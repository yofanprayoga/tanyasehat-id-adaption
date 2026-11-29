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
  it starts a paid run. There is no free quote endpoint. This is confirmed
  by Adaption's own API docs (`POST /autoscientist` has no estimate mode,
  unlike the five dataset tools that do) and by an independent MCP review
  (agentman.ai, 2026-11-18): "Training has no price preview.
  `create_autoscientist_run` launches without an estimate mode."
- `autoscientist.list_models` returns model IDs, sizes, methods and training
  types, but **no pricing/credit field**.
- Adaption does **not publish a stable public dollar price** for
  AutoScientist (therundown.ai, checked 2026-08-29): "The app shows credits
  or costs for configured work, and teams should confirm the current
  training and data-augmentation charges before launching a run."
- Therefore **no numeric cost estimate can be produced before launch** —
  not from the SDK, not from the docs, not from any public source. The only
  way to see the cost is to configure the run in the Adaption web app
  (which shows the cost for configured work) WITHOUT launching it, or to
  ask Adaption support.

## Recommended configuration (free, from `recommend_hyperparams`)

Called 2026-11-30 (read-only, no cost) for the two datasets already on
Adaption. Note the recommended base model DIFFERS by dataset — a fair
two-version comparison must FIX one model for both runs, or the model
difference confounds the data difference.

| | original seed (147 rows) | Invent 200 rows (proxy for improved scale) |
|---|---|---|
| Recommended model | `meta-llama/Llama-4-Scout-17B-16E-Instruct` | `mistralai/Mixtral-8x7B-Instruct-v0.1` |
| Training type | LoRA | LoRA |
| Epochs | 1 | 1 |
| Learning rate | 5e-05 | 5e-05 |
| LoRA r / alpha / dropout | 4 / 8 / 0 | 4 / 8 / 0 |
| Trainable modules | q_proj, v_proj | q_proj, v_proj |

The improved dataset (347 rows) is NOT uploaded to Adaption yet, so no
recommendation exists for it. Uploading it is free (uploads cost 0 credits)
but is a write to the account — it was not done without approval.

## What "sending the estimate" means here

There is no number to send. The honest estimate is: **cost unknown before
launch; balance available 978 credits (verified 2026-11-30); whether 978
covers two LoRA runs + held-out inference is unknowable from any public or
API source.** The next step to get a number is for the account holder to
configure (not launch) the two runs in the Adaption web app and read the
cost it shows, or to ask Adaption support. No run has been started, and
none will be without explicit ACC.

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
