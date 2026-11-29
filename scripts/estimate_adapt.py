import json
from dotenv import load_dotenv
load_dotenv()
from adaption import Adaption
client = Adaption(timeout=120.0)
dataset_id = open("datasets/adaption_seed_dataset_id.txt").read().strip()
column_mapping = {"prompt": "instruction", "completion": "output", "context": ["input"]}
job_specification = {"max_rows": 147}
estimate = client.datasets.adapt(
    dataset_id,
    column_mapping=column_mapping,
    job_specification=job_specification,
    estimate=True,
)
d = estimate.model_dump()
print(json.dumps(d, indent=2, default=str))
with open("evaluation/adapt_estimate_seed.json", "w") as f:
    json.dump(d, f, indent=2, default=str)
print("saved to evaluation/adapt_estimate_seed.json")
