"""Fetch Adaption evaluation for the Invent dataset (read-only, no cost)."""
import json
from dotenv import load_dotenv
load_dotenv()
from adaption import Adaption
client = Adaption(timeout=120.0)
invent_id = open("datasets/adaption_invent_dataset_id.txt").read().strip()
try:
    ev = client.datasets.get_evaluation(invent_id)
    d = ev.model_dump()
    print("evaluation status:", d.get("status"))
    print(json.dumps(d, indent=2, default=str)[:2000])
    with open("evaluation/adaption_eval_invent.json", "w") as f:
        json.dump(d, f, indent=2, default=str)
    print("saved evaluation/adaption_eval_invent.json")
except Exception as e:
    print("get_evaluation FAILED:", type(e).__name__, str(e)[:300])
