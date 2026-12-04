"""Upload the FINAL improved_dataset_v5.jsonl as a training-ready dataset
(TRACK B). Mirrors scripts/upload_v4_final.py exactly: the raw Adapt output
is NOT suitable for training (its 'output' column is the ORIGINAL pre-Adapt
text, and autoscientist.create rejects its column mapping with 400); the
final v5 file holds the improved text, so it is uploaded as a fresh dataset
with processing_mode="raw" + column_mapping. The default ("adapt") mode
leaves the dataset stuck at "awaiting_column_selection".
Pattern: SDK create -> curl PUT -> complete. No Adapt, no estimate here."""
import json, os, hashlib, subprocess
from dotenv import load_dotenv
load_dotenv()
from adaption import Adaption

BASE = "datasets/improved_dataset_v5.jsonl"
client = Adaption(timeout=120.0)
size = os.path.getsize(BASE)
sha = hashlib.sha256(open(BASE, "rb").read()).hexdigest()
print("file:", BASE, "bytes:", size, "sha256:", sha[:16] + "...")
# processing_mode="raw" + column_mapping: materialize straight to a TRAINABLE
# dataset with no adaptation.
resp = client.datasets.create(source={
    "file_format": "jsonl", "name": "tanyasehat-v5-final-raw",
    "processing_mode": "raw",
    "column_mapping": {"prompt": "instruction", "completion": "output",
                       "context": ["input"]},
})
ds_id = resp.dataset_id
print("dataset_id:", ds_id)
url = resp.upload_instructions.url
r = subprocess.run(["curl", "-s", "-o", "/dev/null", "-w", "%{http_code}",
                    "-X", "PUT", "--data-binary", "@" + BASE, url],
                   capture_output=True, text=True)
print("PUT http:", r.stdout.strip())
client.datasets.upload.complete_by_id(ds_id, file_size_bytes=size, sha256=sha)
print("upload completed")
open("datasets/adaption_v5_final_raw_id.txt", "w").write(ds_id)
st = client.datasets.get_status(ds_id)
print("status:", st.status, "| row_count:", st.row_count)
