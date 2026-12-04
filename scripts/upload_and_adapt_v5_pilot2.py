#!/usr/bin/env python3
"""Upload pilot 100 + get Adapt estimate (SPRINT v5 pilot-first).
Uploads datasets/pilot_v5_100_v2.jsonl, waits for import, then estimates Adapt
(max_rows=100). Stops after the estimate; the real pilot run is
scripts/run_adapt_v5_pilot.py, executed only after the credit gate passes
(pilot ~1-2 credits; v5 total cap 80).
Uses env NO_PROXY (SDK httpx quirk) and the project venv.
"""
import hashlib
import json
import os
import subprocess
import time

from dotenv import load_dotenv
load_dotenv()
from adaption import Adaption

BASE = "datasets/pilot_v5_100_v2.jsonl"
client = Adaption(timeout=120.0)
size = os.path.getsize(BASE)
sha = hashlib.sha256(open(BASE, "rb").read()).hexdigest()
print("file:", BASE, "bytes:", size, "sha256:", sha[:16] + "...")
resp = client.datasets.create(
    source={"file_format": "jsonl", "name": "tanyasehat-v5-pilot100-v2"})
ds_id = resp.dataset_id
print("dataset_id:", ds_id)
url = resp.upload_instructions.url
r = subprocess.run(["curl", "-s", "-o", "/dev/null", "-w", "%{http_code}",
                    "-X", "PUT", "--data-binary", "@" + BASE, url],
                   capture_output=True, text=True)
print("PUT http:", r.stdout.strip())
client.datasets.upload.complete_by_id(ds_id, file_size_bytes=size, sha256=sha)
print("upload completed")
open("datasets/adaption_v5_pilot2_id.txt", "w").write(ds_id)
# wait for import (409 if still importing)
for i in range(20):
    s = client.datasets.get_status(ds_id)
    d = s.model_dump()
    print(f"import poll {i}: status={d.get('status')} rows={d.get('row_count')}",
          flush=True)
    if d.get("status") in ("succeeded", "completed", "failed", "error") \
            and d.get("row_count"):
        break
    time.sleep(30)
# estimate adapt (max_rows=100)
est = client.datasets.adapt(
    ds_id,
    column_mapping={"prompt": "instruction", "completion": "output",
                    "context": ["input"]},
    job_specification={"max_rows": 100},
    estimate=True)
d = est.model_dump() if hasattr(est, "model_dump") else est
print("ADAPT PILOT ESTIMATE:", json.dumps(d, default=str)[:800])
json.dump(d, open("evaluation/adapt_estimate_v5_pilot2.json", "w"),
          default=str, indent=1)
print("saved to evaluation/adapt_estimate_v5_pilot2.json")
