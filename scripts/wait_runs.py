import time
from dotenv import load_dotenv
load_dotenv()
from adaption import Adaption
client = Adaption(timeout=120.0)
adapt_id = "49970da2-25ab-42d2-b365-7042857723ee"
invent_id = open("datasets/adaption_invent_dataset_id.txt").read().strip()
deadline = time.time() + 1800  # 30 min max
while time.time() < deadline:
    sa = client.datasets.get_status(adapt_id)
    si = client.datasets.get_status(invent_id)
    print(f"ADAPT: {sa.status} rows={sa.row_count} | INVENT: {si.status} rows={si.row_count}", flush=True)
    if sa.status in ("succeeded", "failed") and si.status in ("succeeded", "failed"):
        break
    time.sleep(60)
print("done polling")
