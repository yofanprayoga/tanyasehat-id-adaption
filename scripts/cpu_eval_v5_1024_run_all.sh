#!/bin/bash
# CPU eval v5 re-run with MAX_LEN=1024 — train 3 After seeds (42/43/44)
# + gen + score + guardrail-text, SEQUENTIAL.
# Mirrors scripts/cpu_eval_v5_run_all.sh EXCEPT:
#   - train script scripts/cpu_eval_train_v5.py --max-len 1024
#     (pre-flight: 0/147 truncated on the v5 sample; 512 truncated 104/147)
#   - output dir evaluation/cpu_eval_v5_1024/ (old 512 files untouched)
#   - completed-dir guard lives in the train script: a finished seed is
#     skipped instantly, an in-progress seed resumes from its checkpoint.
#   - owner order 2026-12-04 14:20 UTC (anti-OOM + speedup): train runs
#     batch 1 + grad-accum 2 (effective batch 2, same as the 512 run) with
#     gradient checkpointing always on; dynamic padding was already in the
#     collator (pads to batch max, never to MAX_LEN), so MAX_LEN stays 1024.
#     OOM escalation on exit 137: --max-len 768 (pre-flight max 646 < 768,
#     still 0/147 truncated).
# Resumable across VM restarts: re-run this script and it picks up where
# it left off (train skip/resume, gen skips answered indices).
# Run detached: setsid nohup bash scripts/cpu_eval_v5_1024_run_all.sh > evaluation/cpu_eval_v5_1024_run_all.log 2>&1 &
set -u
cd ~/workspace/tanyasehat-adaption
export TMPDIR=~/workspace/tmp
PY=.venv-cpu/bin/python
BASE=models/Qwen2.5-0.5B-Instruct
SAMPLE=datasets/cpu_eval_train_after_v5_sample147.jsonl
OUT=evaluation/cpu_eval_v5_1024
V4=evaluation/cpu_eval_v4
MAXLEN=1024

echo "=== v5-1024 run started $(date -u +%FT%TZ) ==="
echo "MAX_LEN=$MAXLEN (pre-flight 0/147 truncated on v5 sample)"

for seed in 42 43 44; do
  # Retry loop (2026-12-04 fix): the plain v5 script moved on to the next
  # seed when train was killed (exit 137), leaving the seed incomplete.
  # Retry a failed seed up to 3 times (resume from checkpoint); abort the
  # whole run instead of silently skipping a seed.
  # OOM ESCALATION LADDER (owner order 2026-12-04 14:20 UTC — never retry
  # the same config after an OOM-kill): exit 137 on attempt 1 -> retry
  # with --max-len 768 (pre-flight max 646 < 768, still 0/147 truncated,
  # same data, only shorter padding). Other exits retry the same config
  # (transient VM-restart kills are not OOM).
  extra_args=""
  attempt=1
  while [ $attempt -le 3 ]; do
    echo "=== $(date -u +%FT%TZ) train After seed $seed (MAX_LEN=$MAXLEN) attempt $attempt $extra_args ==="
    $PY scripts/cpu_eval_train_v5.py --base $BASE --train-file $SAMPLE \
      --out-dir $OUT/model_after_seed$seed --epochs 3 --lr 2e-4 \
      --lora-r 16 --seed $seed --max-len $MAXLEN \
      --batch 1 --grad-accum 2 $extra_args \
      > evaluation/cpu_eval_v5_1024_train_after_seed$seed.log 2>&1
    rc=$?
    echo "train seed $seed attempt $attempt exit: $rc"
    if [ $rc -eq 0 ]; then break; fi
    if [ $rc -eq 137 ] && [ $attempt -eq 1 ]; then
      echo "OOM-kill (137) on attempt 1 -> escalating to --max-len 768"
      extra_args="--max-len 768"
    fi
    attempt=$((attempt + 1))
    if [ $attempt -gt 3 ]; then
      echo "FATAL: train seed $seed failed 3 times, aborting run"
      exit 1
    fi
    sleep 30
  done
done

for f in gen_zeroshot.jsonl gen_before.jsonl; do
  if [ ! -f "$OUT/$f" ]; then
    cp "$V4/$f" "$OUT/$f"
    echo "copied $V4/$f -> $OUT/$f (identical model/decoding/held-out)"
  fi
done

for seed in 42 43 44; do
  echo "=== $(date -u +%FT%TZ) gen After seed $seed ==="
  $PY scripts/cpu_eval_generate_v2.py --base $BASE \
    --adapter-dir $OUT/model_after_seed$seed \
    --out $OUT/gen_after_seed$seed.jsonl \
    --max-new-tokens 180 --repetition-penalty 1.2 --batch 8 --seed 42 \
    > evaluation/cpu_eval_v5_1024_gen_after_seed$seed.log 2>&1
  echo "gen seed $seed exit: $?"
done

echo "=== $(date -u +%FT%TZ) scoring v5-1024 ==="
$PY scripts/cpu_eval_score_v5_1024.py > evaluation/cpu_eval_v5_1024_score.log 2>&1
echo "score exit: $?"

echo "=== $(date -u +%FT%TZ) guardrail-text v5-1024 ==="
$PY scripts/pipeline_eval_guardrail_text_v5_1024.py > evaluation/cpu_eval_v5_1024_guardrail.log 2>&1
echo "guardrail exit: $?"

wc -l $OUT/gen_zeroshot.jsonl $OUT/gen_before.jsonl \
  $OUT/gen_after_seed42.jsonl $OUT/gen_after_seed43.jsonl \
  $OUT/gen_after_seed44.jsonl
echo "=== v5-1024 run done $(date -u +%FT%TZ) ==="
