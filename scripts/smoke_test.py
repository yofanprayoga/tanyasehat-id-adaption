"""Smoke test: verify Adaption API key works via SDK (correct path /api/v1/datasets)."""
import os
from dotenv import load_dotenv

load_dotenv()

from adaption import Adaption

# Longer timeout: default may be too short through the egress proxy
client = Adaption(timeout=120.0)
print("client created")

try:
    ds = client.datasets.list()
    print("datasets.list OK")
    print("datasets:", ds.datasets)
    print("next_cursor:", ds.next_cursor)
except Exception as e:
    print("datasets.list FAILED:", type(e).__name__, str(e)[:300])
