"""AutoScientist training run on v5 (TRACK B). Execute ONLY after the
dilution audit passes AND the credit gate passes.

Config (audit: evaluation/audit_dilution_v5.md):
- Dataset: FINAL v5 file (improved text), raw-mode upload
  datasets/adaption_v5_final_raw_id.txt (615d0fb6..., 1,148 rows).
- Model: Qwen/Qwen3.6-35B-A3B, LoRA r=8/alpha=8, q_proj+v_proj, 1 epoch,
  cosine lr 1e-4, max_iterations=3, target_win_rate=0.8.
- Augmentation: domain 9000 + general 0 (was 9427+9427). General rows
  removed entirely; platform floor is 10,000 effective rows (verified
  live: 0/0 rejected with 400), so 1,148 + 9,000 = 10,148 effective,
  v5 share 11.31% (was 5.74%). Pure-v5 35B training is impossible on
  this platform (floor), this is the best legal config.

Gate (Track B): training estimate 190 (baseline of both prior 35B runs,
018bc465 and 153630fe — recommend_hyperparams returns no credits field)
<= 200 credits AND final remaining 467 - 190 = 277 >= 260.
If the gate fails, STOP before create.

This script ONLY creates the run and records it; waiting is done by
scripts/poll_train_v5.py (resilient, setsid, retry), which writes
evaluation/training_run_v5_final.json on terminal status.
idempotency_key prevents a double-charge on retry."""
import json
from dotenv import load_dotenv
load_dotenv()
from adaption import Adaption

MODEL = "Qwen/Qwen3.6-35B-A3B"
TRAIN_ESTIMATE = 190  # actual cost of both prior 35B runs (same model/iters)
REMAINING_BEFORE = 467  # 1000 - 533 spent (runs/adaption_runs.json)
AUG_DOMAIN_ROWS = 9000
AUG_GENERAL_ROWS = 0
V5_ROWS = 1148

client = Adaption(timeout=120.0)
ds_id = open("datasets/adaption_v5_final_raw_id.txt").read().strip()
print("training dataset_id (final v5, raw mode):", ds_id)

# 1. recommend_hyperparams (derived values; no credits field returned).
rec = client.autoscientist.recommend_hyperparams(
    dataset_id=ds_id, model=MODEL,
    augmentation_domain_rows=AUG_DOMAIN_ROWS,
    augmentation_general_rows=AUG_GENERAL_ROWS)
rec_d = rec.model_dump() if hasattr(rec, "model_dump") else rec
print("RECOMMEND:", json.dumps(rec_d, default=str)[:1200])
json.dump(rec_d, open("evaluation/training_recommend_v5.json", "w"), default=str, indent=1)

# 2. Credit gate.
train_cost = TRAIN_ESTIMATE
for key in ("estimated_credits_consumed", "estimatedCreditsConsumed", "credits"):
    if isinstance(rec_d, dict) and rec_d.get(key):
        train_cost = float(rec_d[key])
        print(f"training cost from recommend_hyperparams ({key}): {train_cost}")
        break
effective = V5_ROWS + AUG_DOMAIN_ROWS + AUG_GENERAL_ROWS
print(f"EFFECTIVE ROWS: {V5_ROWS} + {AUG_DOMAIN_ROWS} + {AUG_GENERAL_ROWS} = {effective} "
      f"(v5 share {V5_ROWS / effective:.2%})")
remaining = REMAINING_BEFORE - train_cost
print(f"GATE: train {train_cost} (max 200); remaining {remaining} (min 260)")
assert train_cost <= 200, f"GATE FAIL: train cost {train_cost} > 200"
assert remaining >= 260, f"GATE FAIL: remaining {remaining} < 260"
print("GATE PASS")

# 3. Create the run. NOTE: column_mapping is OMITTED on purpose — the server
# infers it from the dataset's canonical columns (same lesson as v4: passing
# it explicitly fails with 400 because raw-mode ingest canonicalizes
# instruction/output to internal names).
run = client.autoscientist.create(
    dataset_id=ds_id,
    model=MODEL,
    training_method="instruction",
    data_format="instruction",
    hyperparams={
        "training_type": "lora",
        "n_epochs": 1,
        "learning_rate": 1e-4,
        "lora_r": 8,
        "lora_alpha": 8,
        "lora_trainable_modules": "q_proj,v_proj",
    },
    augmentation_domain_rows=AUG_DOMAIN_ROWS,
    augmentation_general_rows=AUG_GENERAL_ROWS,
    max_iterations=3,
    target_win_rate=0.8,
    idempotency_key="tanyasehat-v5-train-1",
)
run_d = run.model_dump() if hasattr(run, "model_dump") else run
print("TRAIN RUN:", json.dumps(run_d, default=str)[:800])
json.dump(run_d, open("evaluation/training_run_v5.json", "w"), default=str, indent=1)
run_id = run_d.get("experiment_id") or run_d.get("id") or run_d.get("run_id")
print("run_id:", run_id)
open("evaluation/training_run_v5_id.txt", "w").write(str(run_id))
print("NEXT: NO_PROXY='' no_proxy='' setsid .venv/bin/python scripts/poll_train_v5.py")
