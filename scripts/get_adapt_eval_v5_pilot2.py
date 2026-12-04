#!/usr/bin/env python3
"""Fetch the official Adaption quality evaluation for the v5 Pilot #2 Adapt output."""
import json
from dotenv import load_dotenv
load_dotenv()
from adaption import Adaption

client = Adaption(timeout=180.0)
out_id = '88da8e34-cc37-4aac-b226-c3c09c3add67'
ev = client.datasets.get_evaluation(out_id)
d = ev.model_dump()
json.dump(d, open('evaluation/adaption_eval_v5_pilot2.json', 'w'), default=str, indent=1)
q = d.get('quality', {})
print('dataset:', out_id)
print('status:', d.get('status'))
print('quality:', json.dumps(q, indent=1))
