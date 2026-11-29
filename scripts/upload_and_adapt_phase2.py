"""Upload Phase 2 combined raw dataset (1,147 rows) to Adaption via curl pattern,
then run Adapt (estimate first, then run). Budget: Adapt ~16 credits.
"""
import os, json, subprocess, hashlib, time
from dotenv import load_dotenv
load_dotenv()
from adaption import Adaption

client = Adaption(timeout=120.0)
path = "datasets/phase2_combined_raw.jsonl"

# 1. Create dataset
resp = client.datasets.create(source={"file_format": "jsonl", "name": "tanyasehat-phase2-combined-1147"})
dataset_id = resp.dataset_id
url = resp.upload_instructions.url
print("dataset_id:", dataset_id)
with open("datasets/adaption_phase2_combined_id.txt", "w") as f:
    f.write(dataset_id)

# 2. PUT via curl
size = os.path.getsize(path)
sha256 = hashlib.sha256(open(path, "rb").read()).hexdigest()
print(f"file: {path} ({size} bytes) sha256={sha256[:16]}...")
result = subprocess.run(
    ["curl", "-s", "-m", "300", "-w", "\nHTTP:%{http_code} TIME:%{time_total}s\n",
     "-X", "PUT", "--data-binary", f"@{path}",
     "-H", "Content-Type: application/octet-stream",
     url],
    capture_output=True, text=True, timeout=320,
)
print("curl stdout:", result.stdout[-300:])
if "HTTP:200" not in result.stdout:
    raise RuntimeError("S3 PUT failed")

# 3. Complete upload
done = client.datasets.upload.complete_by_id(dataset_id, file_size_bytes=size, sha256=sha256)
print("complete_by_id:", json.dumps(done.model_dump(), default=str)[:300])

# 4. Wait for ingest
for i in range(20):
    s = client.datasets.get_status(dataset_id)
    d = s.model_dump()
    print(f"ingest poll {i}: status={d.get('status')}, rows={d.get('row_count')}", flush=True)
    if d.get("status") == "succeeded" and d.get("row_count"):
        break
    time.sleep(15)

# 5. Adapt estimate (free), then run
est = client.datasets.adapt(
    dataset_id,
    column_mapping={"prompt": "instruction", "completion": "output", "context": ["input"]},
    job_specification={"max_rows": 1147},
    estimate=True,
)
print("ADAPT ESTIMATE:", json.dumps(est.model_dump(), default=str)[:300])
with open("evaluation/adapt_estimate_phase2.json", "w") as f:
    json.dump(est.model_dump(), f, indent=2, default=str)

run = client.datasets.adapt(
    dataset_id,
    column_mapping={"prompt": "instruction", "completion": "output", "context": ["input"]},
    job_specification={"max_rows": 1147},
)
print("ADAPT RUN:", json.dumps(run.model_dump(), default=str)[:400])
with open("evaluation/adapt_run_phase2.json", "w") as f:
    json.dump(run.model_dump(), f, indent=2, default=str)
print("ADAPT dataset id (output):", run.model_dump().get("dataset_id") or run.model_dump().get("id"))
