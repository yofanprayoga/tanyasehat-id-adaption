#!/bin/bash
# Generate held-out 80 for the three v3 After models (seeds 42/43/44).
# Sequential (CPU-bound); each ~10 min. Before + zero-shot already copied
# from round 3 (identical models) into evaluation/cpu_eval_v3/.
set -e
cd ~/workspace/tanyasehat-adaption
for seed in 42 43 44; do
  echo "=== seed $seed $(date -u +%H:%M:%S) ==="
  env TMPDIR=~/workspace/tmp .venv-cpu/bin/python scripts/cpu_eval_generate_v2.py \
    --base models/Qwen2.5-0.5B-Instruct \
    --adapter-dir evaluation/cpu_eval_v3/model_after_seed$seed \
    --out evaluation/cpu_eval_v3/gen_after_seed$seed.jsonl \
    --seed $seed
done
echo "ALL DONE $(date -u +%H:%M:%S)"
