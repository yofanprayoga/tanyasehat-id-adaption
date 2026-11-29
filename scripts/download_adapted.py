"""Download the adapted seed dataset + fetch its Adaption evaluation."""
import json
from dotenv import load_dotenv
load_dotenv()
from adaption import Adaption
client = Adaption(timeout=120.0)
adapt_id = "49970da2-25ab-42d2-b365-7042857723ee"

# Download as JSONL
print("downloading adapted dataset ...")
resp = client.datasets.download(adapt_id, file_format="jsonl")
resp.write_to_file("datasets/adapted_seed.jsonl")
print("saved datasets/adapted_seed.jsonl")

# Fetch Adaption evaluation (may lag adaptation)
try:
    ev = client.datasets.get_evaluation(adapt_id)
    d = ev.model_dump()
    print("evaluation status:", d.get("status"))
    print(json.dumps(d, indent=2, default=str)[:1200])
    with open("evaluation/adaption_eval_adapt.json", "w") as f:
        json.dump(d, f, indent=2, default=str)
except Exception as e:
    print("get_evaluation FAILED:", type(e).__name__, str(e)[:200])
