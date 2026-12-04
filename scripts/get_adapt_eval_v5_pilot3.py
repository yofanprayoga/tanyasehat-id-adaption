#!/usr/bin/env python3
"""Fetch the official Adaption quality evaluation for the v5 Pilot #3 Adapt output."""
import json
from dotenv import load_dotenv
load_dotenv()
from adaption import Adaption

client = Adaption(timeout=180.0)
out_id = '3ae5cb2a-5c56-45db-b242-ffce9ea0e944'
ev = client.datasets.get_evaluation(out_id)
d = ev.model_dump()
json.dump(d, open('evaluation/adaption_eval_v5_pilot3.json', 'w'), default=str, indent=1)
q = d.get('quality', {})
print('dataset:', out_id)
print('status:', d.get('status'))
print('quality:', json.dumps(q, indent=1))
