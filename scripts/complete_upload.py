import os, json, hashlib
from dotenv import load_dotenv
load_dotenv()
from adaption import Adaption
client = Adaption(timeout=120.0)
dataset_id = open("datasets/adaption_seed_dataset_id.txt").read().strip()
path = "datasets/original_dataset.jsonl"
size = os.path.getsize(path)
sha256 = hashlib.sha256(open(path, "rb").read()).hexdigest()
done = client.datasets.upload.complete_by_id(dataset_id, file_size_bytes=size, sha256=sha256)
print("complete_by_id OK:", json.dumps(done.model_dump(), default=str)[:400])
# check status
st = client.datasets.get_status(dataset_id)
print("status:", st.status, "| row_count:", st.row_count)
