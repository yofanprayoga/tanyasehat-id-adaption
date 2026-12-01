"""Upload v3 base + get Adapt estimate + run Adapt (QC ronde 4, langkah 3).
Pattern: SDK create -> curl PUT to presigned URL -> complete -> adapt(estimate)
-> adapt(run). QC ronde 4 authorizes the Adapt; estimate is checked first and
reported before the run. Uses env -u NO_PROXY (SDK httpx quirk) and the
project venv."""
import json, os, subprocess, sys, hashlib
from dotenv import load_dotenv
load_dotenv()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from adaption import Adaption

BASE = "datasets/improved_dataset_v3_base.jsonl"
client = Adaption(timeout=120.0)
size = os.path.getsize(BASE)
sha = hashlib.sha256(open(BASE, "rb").read()).hexdigest()
print("file:", BASE, "bytes:", size, "sha256:", sha[:16] + "...")
resp = client.datasets.create(source={"file_format": "jsonl", "name": "tanyasehat-v3-base"})
ds_id = resp.dataset_id
print("dataset_id:", ds_id)
url = resp.upload_instructions.url
r = subprocess.run(["curl", "-s", "-o", "/dev/null", "-w", "%{http_code}",
                    "-X", "PUT", "--data-binary", "@" + BASE, url],
                   capture_output=True, text=True)
print("PUT http:", r.stdout.strip())
client.datasets.upload.complete_by_id(ds_id, file_size_bytes=size, sha256=sha)
print("upload completed")
open("datasets/adaption_v3_base_id.txt", "w").write(ds_id)
# estimate adapt
est = client.datasets.adapt(
    ds_id,
    column_mapping={"prompt": "instruction", "completion": "output",
                    "context": ["input"]},
    job_specification={"max_rows": 1109},
    estimate=True)
print("ADAPT ESTIMATE:", json.dumps(est.model_dump() if hasattr(est, "model_dump") else est, default=str)[:800])
json.dump(est.model_dump() if hasattr(est, "model_dump") else est,
          open("evaluation/adapt_estimate_v3.json", "w"), default=str, indent=1)
