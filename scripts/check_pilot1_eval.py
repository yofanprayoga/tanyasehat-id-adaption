#!/usr/bin/env python3
"""Check Adapt v5 pilot #1 output dataset status + quality eval (direct API)."""
import json
from dotenv import load_dotenv
load_dotenv()
from adaption import Adaption

c = Adaption(timeout=180.0)
out_id = '8ac507be-8264-45a8-a65b-7708833e3339'
print('=== output dataset status ===')
try:
    s = c.datasets.get_status(out_id)
    d = s.model_dump() if hasattr(s, 'model_dump') else dict(s)
    print(json.dumps(d, default=str, indent=1)[:1200])
except Exception as e:
    print('get_status failed:', type(e).__name__, str(e)[:300])

print('=== output dataset (full) ===')
try:
    ds = c.datasets.get(out_id)
    print(str(ds)[:1200])
except Exception as e:
    print('datasets.get failed:', type(e).__name__, str(e)[:300])
