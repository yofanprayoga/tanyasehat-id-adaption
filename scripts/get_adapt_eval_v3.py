"""Fetch the official Adaption quality evaluation for the v3 Adapt output."""
import json
from dotenv import load_dotenv
load_dotenv()
from adaption import Adaption

client = Adaption(timeout=120.0)
out_id = open("datasets/adaption_v3_output_id.txt").read().strip()
ev = client.datasets.get_evaluation(out_id)
d = ev.model_dump()
json.dump(d, open("evaluation/adaption_eval_v3_adapt.json", "w"), default=str, indent=1)
q = d.get("quality", {})
print("dataset:", out_id)
print("status:", d.get("status"))
print("quality:", json.dumps(q, indent=1))
