"""AutoScientist training run on v4 (TAHAP 2). Execute ONLY after Adapt v4
succeeds AND the credit gate passes.

Gate (Yofan): Adapt v4 actual (12) + training estimate (190 baseline from
run 018bc465, or recommend_hyperparams cost if returned) <= 250 credits AND
final remaining >= 400 (684 - total). If the gate fails, STOP before create.

Mirrors run 018bc465 (web app): Qwen3.6-35B, LoRA r=8/alpha=8, q_proj+v_proj,
1 epoch, cosine lr 1e-4, max_iterations=3, target_win_rate=0.8, augmentation
domain 9427 + general 9427 (server-side expansion, ~20k effective rows).
idempotency_key prevents a double-charge on retry.
Polls with wait_for_completion (timeout 4h)."""
import json, time
from dotenv import load_dotenv
load_dotenv()
from adaption import Adaption

MODEL = "togethercomputer/Qwen3.6-35B-A3B_bnb_4bit_t"
TRAIN_ESTIMATE = 190  # actual cost of run 018bc465 (same config)
REMAINING_BEFORE = 684  # 1000 - 316 spent (runs/adaption_runs.json)
ADAPT_V4_ACTUAL = 12  # from evaluation/adapt_run_v4.json

client = Adaption(timeout=120.0)
ds_id = open("datasets/adaption_v4_output_id.txt").read().strip()
print("training dataset_id (Adapt v4 output):", ds_id)

# 1. recommend_hyperparams (derived values + cost if returned)
rec = client.autoscientist.recommend_hyperparams(
    dataset_id=ds_id, model=MODEL,
    augmentation_domain_rows=9427, augmentation_general_rows=9427)
rec_d = rec.model_dump() if hasattr(rec, "model_dump") else rec
print("RECOMMEND:", json.dumps(rec_d, default=str)[:1200])
json.dump(rec_d, open("evaluation/training_recommend_v4.json", "w"), default=str, indent=1)

# 2. Credit gate.
train_cost = TRAIN_ESTIMATE
for key in ("estimated_credits_consumed", "estimatedCreditsConsumed", "credits"):
    if isinstance(rec_d, dict) and rec_d.get(key):
        train_cost = float(rec_d[key])
        print(f"training cost from recommend_hyperparams ({key}): {train_cost}")
        break
total = ADAPT_V4_ACTUAL + train_cost
remaining = REMAINING_BEFORE - total
print(f"GATE: adapt {ADAPT_V4_ACTUAL} + train {train_cost} = {total} (max 250); remaining {remaining} (min 400)")
assert total <= 250, f"GATE FAIL: total {total} > 250"
assert remaining >= 400, f"GATE FAIL: remaining {remaining} < 400"
print("GATE PASS")

# 3. Create the run.
run = client.autoscientist.create(
    dataset_id=ds_id,
    model=MODEL,
    training_method="instruction",
    data_format="instruction",
    column_mapping={"prompt": "instruction", "completion": "output"},
    hyperparams={
        "training_type": "lora",
        "n_epochs": 1,
        "learning_rate": 1e-4,
        "lora_r": 8,
        "lora_alpha": 8,
        "lora_trainable_modules": "q_proj,v_proj",
    },
    augmentation_domain_rows=9427,
    augmentation_general_rows=9427,
    max_iterations=3,
    target_win_rate=0.8,
    idempotency_key="tanyasehat-v4-train-1",
)
run_d = run.model_dump() if hasattr(run, "model_dump") else run
print("TRAIN RUN:", json.dumps(run_d, default=str)[:800])
json.dump(run_d, open("evaluation/training_run_v4.json", "w"), default=str, indent=1)
run_id = run_d.get("experiment_id") or run_d.get("id") or run_d.get("run_id")
print("run_id:", run_id)
open("evaluation/training_run_v4_id.txt", "w").write(str(run_id))

# 4. Wait for completion (up to 4h).
final = client.autoscientist.wait_for_completion(run_id, timeout=14400.0)
fin_d = final.model_dump() if hasattr(final, "model_dump") else final
print("FINAL:", json.dumps(fin_d, default=str)[:1200])
json.dump(fin_d, open("evaluation/training_run_v4_final.json", "w"), default=str, indent=1)
print("status:", fin_d.get("status"), "| best_win_rate:", fin_d.get("best_win_rate"))
