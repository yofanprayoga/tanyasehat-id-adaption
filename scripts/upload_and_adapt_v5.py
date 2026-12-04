"""Upload v5 + get Adapt estimate (TAHAP 2).
Pattern: SDK create -> curl PUT to presigned URL -> complete -> adapt(estimate).
Stops after the estimate; the real run is scripts/run_adapt_v5.py, executed
only after the credit gate passes (estimate ~12 credits; v5 total cap 80, remaining
>= 400). Uses env NO_PROXY (SDK httpx quirk) and the project venv."""
import json, os, subprocess, sys, hashlib
from dotenv import load_dotenv
load_dotenv()
from adaption import Adaption

BASE = "datasets/improved_dataset_v5.jsonl"
client = Adaption(timeout=120.0)
size = os.path.getsize(BASE)
sha = hashlib.sha256(open(BASE, "rb").read()).hexdigest()
print("file:", BASE, "bytes:", size, "sha256:", sha[:16] + "...")
resp = client.datasets.create(source={"file_format": "jsonl", "name": "tanyasehat-v5"})
ds_id = resp.dataset_id
print("dataset_id:", ds_id)
url = resp.upload_instructions.url
r = subprocess.run(["curl", "-s", "-o", "/dev/null", "-w", "%{http_code}",
                    "-X", "PUT", "--data-binary", "@" + BASE, url],
                   capture_output=True, text=True)
print("PUT http:", r.stdout.strip())
client.datasets.upload.complete_by_id(ds_id, file_size_bytes=size, sha256=sha)
print("upload completed")
open("datasets/adaption_v5_id.txt", "w").write(ds_id)
# estimate adapt
est = client.datasets.adapt(
    ds_id,
    column_mapping={"prompt": "instruction", "completion": "output",
                    "context": ["input"]},
    job_specification={"max_rows": 1148},
    estimate=True)
d = est.model_dump() if hasattr(est, "model_dump") else est
print("ADAPT ESTIMATE:", json.dumps(d, default=str)[:800])
json.dump(d, open("evaluation/adapt_estimate_v5.json", "w"), default=str, indent=1)
print("saved to evaluation/adapt_estimate_v5.json")
