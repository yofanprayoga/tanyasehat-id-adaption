#!/bin/bash
# CPU eval round 4 — v3 generation + scoring (QC ronde 4, syarat (c)).
# Runs AFTER all three After trainings (seeds 42/43/44) complete.
# Sequential on purpose: the parallel attempt (30 Nov 20:01 WIB) starved
# both processes and killed the run. Generation is resumable — the
# generate script skips already-answered indices.
# Zero-shot + Before are NOT re-generated: same base model, same frozen
# held-out 80, same greedy decoding (seed 42, rep penalty 1.2, 180
# tokens) as the v2 run, so the v2 outputs are copied verbatim.
set -u
cd ~/workspace/tanyasehat-adaption
export TMPDIR=~/workspace/tmp
PY=.venv-cpu/bin/python
BASE=models/Qwen2.5-0.5B-Instruct
OUT=evaluation/cpu_eval_v3
V2=evaluation/cpu_eval_v2

for f in gen_zeroshot.jsonl gen_before.jsonl; do
  if [ ! -f "$OUT/$f" ]; then
    cp "$V2/$f" "$OUT/$f"
    echo "copied $V2/$f -> $OUT/$f (identical model/decoding/held-out)"
  fi
done

for seed in 42 43 44; do
  echo "=== $(date -u +%FT%TZ) After seed $seed ==="
  $PY scripts/cpu_eval_generate_v2.py --base $BASE \
    --adapter-dir $OUT/model_after_seed$seed \
    --out $OUT/gen_after_seed$seed.jsonl \
    --max-new-tokens 180 --repetition-penalty 1.2 --batch 8 --seed 42 \
    > evaluation/cpu_eval_v3_gen_after_seed$seed.log 2>&1
  echo "after seed $seed exit: $?"
done

echo "=== $(date -u +%FT%TZ) scoring ==="
$PY scripts/cpu_eval_score_v3.py > evaluation/cpu_eval_v3_score.log 2>&1
echo "score exit: $?"
wc -l $OUT/gen_zeroshot.jsonl $OUT/gen_before.jsonl \
  $OUT/gen_after_seed42.jsonl $OUT/gen_after_seed43.jsonl \
  $OUT/gen_after_seed44.jsonl
echo "=== pipeline done $(date -u +%FT%TZ) ==="
