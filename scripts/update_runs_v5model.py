#!/usr/bin/env python3
"""Add AutoScientist training v5 run to runs/adaption_runs.json (credits ESTIMATED)."""
import json

d = json.load(open('runs/adaption_runs.json'))

entry = {
    "id": "f202d114-3119-4a12-b85f-08398d738f9b",
    "run": "AutoScientist training v5 (SPRINT v5-MODEL, API)",
    "method": "autoscientist (LoRA r=8, alpha=8, target q_proj+v_proj, 1 epoch, cosine lr 1e-4, 2x NVIDIA H100 80GB)",
    "config": {
        "base_model": "Qwen/Qwen3.6-35B-A3B",
        "training_data": "final v5 dataset 615d0fb6-13ff-492f-aa15-0dd1561085c1 (1,148 rows, raw mode) + augmentation 9,000 domain + 0 general (~10,148 effective)",
        "augmentation_domain_rows": 9000,
        "augmentation_general_rows": 0,
        "dilution_floor_note": "platform floor 10,000 effective rows (probe (0,0) rejected 400); minimum dilution 88.52%",
        "warm_start": None,
        "column_mapping": "inferred by server (explicit mapping rejected 400; raw ingest canonicalizes columns)"
    },
    "credits": 190,
    "credits_note": "ESTIMATE (baseline: two previous 35B runs, both exactly 190). ACTUAL COST UNKNOWN via API — SDK has no billing/credit endpoint; verify final balance in the Adaption web app. Do not treat 190 as verified.",
    "actual_credits": "UNKNOWN",
    "estimated_minutes": None,
    "iterations": 1,
    "max_iterations": 3,
    "win_rate_target": 0.8,
    "record": "evaluation/training_run_v5.json, evaluation/training_run_v5_final.json, evaluation/audit_dilution_v5.md",
    "status": "succeeded (1/3 iterations, early stop without explanation, completed 2026-12-04 10:25:42 UTC)",
    "best_win_rate": 0.3351,
    "win_rate_target_reached": False,
    "artifact": "evaluation/trained_model_f202d114.bin",
    "artifact_sha256": "cbefc94f4f1f46f754b8c0b1df456688f9c9fc8bdc687422314ceac149a3d414",
    "artifact_bytes": 7681022
}
d['runs'].append(entry)

d['credits']['breakdown']['training_v5'] = 190
d['credits']['spent_total'] = 723
d['credits']['remaining'] = 277
d['credits']['note'] = ("spent_total/remaining are ESTIMATED: training v5 credits=190 is an "
    "estimate (actual UNKNOWN via API — verify in web app). All other entries verified.")

json.dump(d, open('runs/adaption_runs.json', 'w'), indent=2, ensure_ascii=False)
print('runs:', len(d['runs']))
print('spent_total:', d['credits']['spent_total'], '| remaining:', d['credits']['remaining'], '(ESTIMATED)')
print('last run:', d['runs'][-1]['id'][:20], '| win:', d['runs'][-1]['best_win_rate'])
