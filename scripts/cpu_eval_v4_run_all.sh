#!/bin/bash
# CPU eval v4 — train 3 After seeds (42/43/44) + gen + score, SEQUENTIAL.
# Mirrors the v3 run (scripts/cpu_eval_run_gen_score_v3.sh + v3 train logs).
# Resumable: train auto-resumes from latest checkpoint in out-dir
# (scripts/cpu_eval_train_v2.py); gen skips already-answered indices.
# Run detached: setsid nohup bash scripts/cpu_eval_v4_run_all.sh > evaluation/cpu_eval_v4_run_all.log 2>&1 &
set -u
cd ~/workspace/tanyasehat-adaption
export TMPDIR=~/workspace/tmp
PY=.venv-cpu/bin/python
BASE=models/Qwen2.5-0.5B-Instruct
SAMPLE=datasets/cpu_eval_train_after_v4_sample147.jsonl
OUT=evaluation/cpu_eval_v4
V3=evaluation/cpu_eval_v3

echo "=== v4 run started $(date -u +%FT%TZ) ==="

for seed in 42 43 44; do
  echo "=== $(date -u +%FT%TZ) train After seed $seed ==="
  $PY scripts/cpu_eval_train_v2.py --base $BASE --train-file $SAMPLE \
    --out-dir $OUT/model_after_seed$seed --epochs 3 --lr 2e-4 \
    --lora-r 16 --seed $seed \
    > evaluation/cpu_eval_v4_train_after_seed$seed.log 2>&1
  echo "train seed $seed exit: $?"
done

for f in gen_zeroshot.jsonl gen_before.jsonl; do
  if [ ! -f "$OUT/$f" ]; then
    cp "$V3/$f" "$OUT/$f"
    echo "copied $V3/$f -> $OUT/$f (identical model/decoding/held-out)"
  fi
done

for seed in 42 43 44; do
  echo "=== $(date -u +%FT%TZ) gen After seed $seed ==="
  $PY scripts/cpu_eval_generate_v2.py --base $BASE \
    --adapter-dir $OUT/model_after_seed$seed \
    --out $OUT/gen_after_seed$seed.jsonl \
    --max-new-tokens 180 --repetition-penalty 1.2 --batch 8 --seed 42 \
    > evaluation/cpu_eval_v4_gen_after_seed$seed.log 2>&1
  echo "gen seed $seed exit: $?"
done

echo "=== $(date -u +%FT%TZ) scoring v4 ==="
$PY scripts/cpu_eval_score_v4.py > evaluation/cpu_eval_v4_score.log 2>&1
echo "score exit: $?"
wc -l $OUT/gen_zeroshot.jsonl $OUT/gen_before.jsonl \
  $OUT/gen_after_seed42.jsonl $OUT/gen_after_seed43.jsonl \
  $OUT/gen_after_seed44.jsonl
echo "=== v4 run done $(date -u +%FT%TZ) ==="
