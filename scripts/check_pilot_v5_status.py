#!/usr/bin/env python3
"""Check Adapt v5 pilot run status via API."""
import json
from dotenv import load_dotenv
load_dotenv()
from adaption import Adaption

c = Adaption(timeout=120.0)
pilot_id = open('datasets/adaption_v5_pilot_id.txt').read().strip()
print('pilot id:', pilot_id)
# pilot id file may contain the dataset id; try datasets.get
try:
    d = c.datasets.get(pilot_id)
    print('dataset:', str(d)[:500])
except Exception as e:
    print('datasets.get failed:', type(e).__name__, str(e)[:200])
# try listing recent adapt runs / datasets
try:
    ds = c.datasets.list()
    print('datasets list type:', type(ds).__name__)
    items = getattr(ds, 'data', None) or getattr(ds, 'datasets', None) or ds
    print('list:', str(items)[:800])
except Exception as e:
    print('datasets.list failed:', type(e).__name__, str(e)[:200])
