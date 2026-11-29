import time
from dotenv import load_dotenv
load_dotenv()
from adaption import Adaption
client = Adaption(timeout=120.0)
invent_id = open("datasets/adaption_invent_dataset_id.txt").read().strip()
deadline = time.time() + 2400  # 40 min max
while time.time() < deadline:
    si = client.datasets.get_status(invent_id)
    print(f"INVENT: {si.status} rows={si.row_count}", flush=True)
    if si.status in ("succeeded", "failed"):
        break
    time.sleep(60)
print("done polling invent")
