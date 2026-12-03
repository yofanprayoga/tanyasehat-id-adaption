#!/usr/bin/env python3
"""Finalize training v4 run 153630fe: write final JSON + update runs file."""
import json
from dotenv import load_dotenv
load_dotenv()
from adaption import Adaption

RUN_ID = '153630fe-8abf-4fa3-8e25-8a565f15bbb0'
c = Adaption(timeout=120.0)
r = c.autoscientist.get(RUN_ID)
d = r.model_dump() if hasattr(r, 'model_dump') else dict(r)
d['model_artifact'] = {
    'file': 'evaluation/trained_model_153630fe.bin',
    'bytes': 7683948,
    'sha256': '137faa82cdfb39cf59a32168b833d01a2ef02728189c780e155ab7c2872411d2',
}
json.dump(d, open('evaluation/training_run_v4_final.json', 'w'), default=str, indent=1)
print('wrote evaluation/training_run_v4_final.json')
print('status:', d.get('status'), '| iter:', d.get('iterations_completed'), '/',
      d.get('max_iterations'), '| best_win_rate:', d.get('best_win_rate'),
      '| completed_at:', d.get('completed_at'))

runs = json.load(open('runs/adaption_runs.json'))
for run in runs.get('runs', []):
    if run.get('id', '').startswith('153630fe'):
        run['status'] = 'succeeded (3/3 iterations, completed 2026-12-03 22:14:29 UTC)'
        run['best_win_rate'] = 0.3163
        run['iterations'] = 3
        run['win_rate_target'] = 0.8
        run['win_rate_target_reached'] = False
        run['artifact'] = 'evaluation/trained_model_153630fe.bin'
        run['artifact_sha256'] = '137faa82cdfb39cf59a32168b833d01a2ef02728189c780e155ab7c2872411d2'
        run['artifact_bytes'] = 7683948
        print('updated run 10:', run.get('id', '')[:20])
json.dump(runs, open('runs/adaption_runs.json', 'w'), indent=2, ensure_ascii=False)
print('runs file updated; total runs:', len(runs.get('runs', [])))
print('total credits:', sum(x.get('credits', 0) for x in runs.get('runs', [])))
