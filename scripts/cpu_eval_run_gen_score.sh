#!/bin/bash
# CPU eval round 3 — sequential generation + scoring (QC ronde 3, syarat (c)).
# Runs AFTER the After training completes. Sequential on purpose: the
# parallel attempt (20:01 WIB) starved both processes and killed the run.
# Each step logs to its own file; the script is idempotent — generation
# scripts skip already-answered indices, so a restart resumes cleanly.
set -u
cd ~/workspace/tanyasehat-adaption
export TMPDIR=~/workspace/tmp
PY=.venv-cpu/bin/python
BASE=models/Qwen2.5-0.5B-Instruct
OUT=evaluation/cpu_eval_v2

echo "=== $(date -u +%FT%TZ) zero-shot baseline ==="
$PY scripts/cpu_eval_generate_v2.py --base $BASE \
  --out $OUT/gen_zeroshot.jsonl --max-new-tokens 180 \
  --repetition-penalty 1.2 --batch 8 --seed 42 \
  > evaluation/cpu_eval_v2_gen_zeroshot.log 2>&1
echo "zeroshot exit: $?"

echo "=== $(date -u +%FT%TZ) Before ==="
$PY scripts/cpu_eval_generate_v2.py --base $BASE \
  --adapter-dir $OUT/model_before --out $OUT/gen_before.jsonl \
  --max-new-tokens 180 --repetition-penalty 1.2 --batch 8 --seed 42 \
  > evaluation/cpu_eval_v2_gen_before.log 2>&1
echo "before exit: $?"

echo "=== $(date -u +%FT%TZ) After ==="
$PY scripts/cpu_eval_generate_v2.py --base $BASE \
  --adapter-dir $OUT/model_after --out $OUT/gen_after.jsonl \
  --max-new-tokens 180 --repetition-penalty 1.2 --batch 8 --seed 42 \
  > evaluation/cpu_eval_v2_gen_after.log 2>&1
echo "after exit: $?"

echo "=== $(date -u +%FT%TZ) scoring ==="
$PY scripts/cpu_eval_score_v2.py > evaluation/cpu_eval_v2_score.log 2>&1
echo "score exit: $?"
wc -l $OUT/gen_zeroshot.jsonl $OUT/gen_before.jsonl $OUT/gen_after.jsonl
echo "=== pipeline done $(date -u +%FT%TZ) ==="
