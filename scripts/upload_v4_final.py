"""Upload the FINAL improved_dataset_v4.jsonl as a training-ready dataset
(TAHAP 2, STEP 3). The raw Adapt output (4abbec14) is NOT suitable for
training: its 'output' column is the ORIGINAL pre-Adapt text, and
autoscientist.create rejects its column mapping (400). The final v4 file
contains the improved (enhanced + normalized + guardrailed) text, so it is
uploaded as a fresh dataset and used as the training input.
Pattern: SDK create -> curl PUT -> complete. No Adapt, no estimate here."""
import json, os, hashlib, subprocess
from dotenv import load_dotenv
load_dotenv()
from adaption import Adaption

BASE = "datasets/improved_dataset_v4.jsonl"
client = Adaption(timeout=120.0)
size = os.path.getsize(BASE)
sha = hashlib.sha256(open(BASE, "rb").read()).hexdigest()
print("file:", BASE, "bytes:", size, "sha256:", sha[:16] + "...")
# processing_mode="raw" + column_mapping: materialize straight to a TRAINABLE
# dataset with no adaptation. The default ("adapt") leaves the dataset stuck
# at "awaiting_column_selection" (76770e60) because it waits for the
# adaptation pipeline's column selection. Raw mode needs the mapping up front.
resp = client.datasets.create(source={
    "file_format": "jsonl", "name": "tanyasehat-v4-final-raw",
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
open("datasets/adaption_v4_final_raw_id.txt", "w").write(ds_id)
st = client.datasets.get_status(ds_id)
print("status:", st.status, "| row_count:", st.row_count)
