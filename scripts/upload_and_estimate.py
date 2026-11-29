"""Upload seed dataset to Adaption, get Adapt estimate (no credits spent on estimate)."""
import os, time, json
from dotenv import load_dotenv
load_dotenv()
from adaption import Adaption

client = Adaption(timeout=120.0)

# 1. Upload the seed file
print("Uploading datasets/original_dataset.jsonl ...")
dataset = client.datasets.upload_file("datasets/original_dataset.jsonl")
dataset_id = dataset.dataset_id
print("dataset_id:", dataset_id)

# 2. Wait for ingestion
for _ in range(60):
    status = client.datasets.get_status(dataset_id)
    if status.status == "failed":
        raise RuntimeError(f"Ingestion failed: {status.error_data}")
    if status.row_count is not None:
        print(f"Imported {status.row_count} rows, status={status.status}")
        break
    time.sleep(5)
else:
    raise RuntimeError("Ingestion timed out")

# 3. Estimate Adapt (validates config, returns quote, no charge)
column_mapping = {"prompt": "instruction", "completion": "output", "context": ["input"]}
job_specification = {"max_rows": 147}
estimate = client.datasets.adapt(
    dataset_id,
    column_mapping=column_mapping,
    job_specification=job_specification,
    estimate=True,
)
print("ESTIMATE:", json.dumps(estimate.model_dump(), indent=2, default=str)[:1500])

# Save dataset_id for the next step
with open("datasets/adaption_seed_dataset_id.txt", "w") as f:
    f.write(dataset_id)
print("saved dataset_id to datasets/adaption_seed_dataset_id.txt")
