#!/bin/bash
# CPU eval v5-1024 ABLASI 2 — re-generate 3 After seeds with max_new_tokens=320
# PLUS the deterministic clinical wrapper (scripts/wrap_prompt_v5.py) applied
# IN MEMORY at inference time. NO retrain, 0 credits.
# Tests whether aligning the prompt format at inference recovers ROUGE-L,
# Indonesian, disclaimer, and care on v5-1024 (EVAL.md §12.5).
# datasets/held_out_eval.jsonl is NEVER modified; the output rows keep
# "instruction" = the RAW held-out prompt and add "wrapped_prompt".
# zeroshot/before are the v4 180-token generations copied byte-identical
# (fixed baseline — same caveat as Ablasi 1, see EVAL.md §12.5).
# Resumable across VM restarts: generate skips answered indices.
# Run detached: setsid nohup bash scripts/cpu_eval_v5_1024_320_wrapped_run_all.sh > evaluation/cpu_eval_v5_1024_320_wrapped_run_all.log 2>&1 &
set -u
cd ~/workspace/tanyasehat-adaption
export TMPDIR=~/workspace/tmp
PY=.venv-cpu/bin/python
BASE=models/Qwen2.5-0.5B-Instruct
OUT=evaluation/cpu_eval_v5_1024_320tok_wrapped
ADAPTERS=evaluation/cpu_eval_v5_1024
mkdir -p $OUT

echo "=== v5-1024-320tok-wrapped run started $(date -u +%FT%TZ) ==="

for f in gen_zeroshot.jsonl gen_before.jsonl; do
  if [ ! -f "$OUT/$f" ]; then
    cp evaluation/cpu_eval_v4/$f "$OUT/$f"
    echo "copied evaluation/cpu_eval_v4/$f -> $OUT/$f (180-token generations, fixed baseline)"
  fi
done

for seed in 42 43 44; do
  echo "=== $(date -u +%FT%TZ) gen After seed $seed (max_new_tokens=320, wrapped prompt) ==="
  $PY scripts/cpu_eval_generate_v5_wrapped.py --base $BASE \
    --adapter-dir $ADAPTERS/model_after_seed$seed \
    --out $OUT/gen_after_seed${seed}_320.jsonl \
    --max-new-tokens 320 --repetition-penalty 1.2 --batch 8 --seed 42 \
    > evaluation/cpu_eval_v5_1024_320_wrapped_gen_after_seed$seed.log 2>&1
  echo "gen seed $seed exit: $?"
  cp $OUT/gen_after_seed${seed}_320.jsonl $OUT/gen_after_seed$seed.jsonl
  echo "aliased gen_after_seed${seed}_320.jsonl -> gen_after_seed$seed.jsonl (scorer-compatible name; _320 file is canonical)"
done

echo "=== $(date -u +%FT%TZ) scoring v5-1024-320tok-wrapped ==="
$PY scripts/cpu_eval_score_v5_1024_320_wrapped.py > evaluation/cpu_eval_v5_1024_320_wrapped_score.log 2>&1
echo "score exit: $?"

echo "=== $(date -u +%FT%TZ) guardrail-text v5-1024-320tok-wrapped ==="
$PY scripts/pipeline_eval_guardrail_text_v5_1024_320_wrapped.py > evaluation/cpu_eval_v5_1024_320_wrapped_guardrail.log 2>&1
echo "guardrail exit: $?"

wc -l $OUT/gen_zeroshot.jsonl $OUT/gen_before.jsonl \
  $OUT/gen_after_seed42_320.jsonl $OUT/gen_after_seed43_320.jsonl \
  $OUT/gen_after_seed44_320.jsonl
echo "=== v5-1024-320tok-wrapped run done $(date -u +%FT%TZ) ==="
