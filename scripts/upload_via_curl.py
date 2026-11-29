"""Create dataset via SDK, PUT file to S3 via curl, complete via SDK.
Uses the existing pending dataset if its URL is still fresh, else creates new.
"""
import os, json, subprocess, hashlib
from dotenv import load_dotenv
load_dotenv()
from adaption import Adaption

client = Adaption(timeout=120.0)

# Create a fresh dataset (gets a fresh presigned S3 URL, valid 1h)
resp = client.datasets.create(source={"file_format": "jsonl", "name": "tanyasehat-seed"})
dataset_id = resp.dataset_id
url = resp.upload_instructions.url
print("dataset_id:", dataset_id)
print("s3 url host:", url.split("/")[2])
with open("datasets/adaption_seed_dataset_id.txt", "w") as f:
    f.write(dataset_id)

# PUT via curl (handles the egress proxy reliably)
path = "datasets/original_dataset.jsonl"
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
print("curl stderr:", result.stderr[-300:])
if "HTTP:200" not in result.stdout:
    raise RuntimeError("S3 PUT failed")

# Complete the upload
done = client.upload.complete_by_id(dataset_id, file_size_bytes=size, sha256=sha256)
print("complete_by_id:", json.dumps(done.model_dump(), default=str)[:300])
print("DATASET_ID:", dataset_id)
