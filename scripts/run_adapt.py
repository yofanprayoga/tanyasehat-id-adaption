import json, time
from dotenv import load_dotenv
load_dotenv()
from adaption import Adaption
client = Adaption(timeout=120.0)
dataset_id = open("datasets/adaption_seed_dataset_id.txt").read().strip()
column_mapping = {"prompt": "instruction", "completion": "output", "context": ["input"]}
job_specification = {"max_rows": 147}
run = client.datasets.adapt(
    dataset_id,
    column_mapping=column_mapping,
    job_specification=job_specification,
)
print("run started:", json.dumps(run.model_dump(), default=str)[:300])
with open("evaluation/adapt_run_seed.json", "w") as f:
    json.dump(run.model_dump(), f, indent=2, default=str)
print("run_id:", run.run_id)
