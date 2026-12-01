"""Run Adapt on the v3 base (QC ronde 4, langkah 3). Estimate was 12 credits /
~24 min (evaluation/adapt_estimate_v3.json). QC ronde 4 authorizes this run."""
import json, os, time
from dotenv import load_dotenv
load_dotenv()
from adaption import Adaption

client = Adaption(timeout=120.0)
ds_id = open("datasets/adaption_v3_base_id.txt").read().strip()
print("input dataset_id:", ds_id)
run = client.datasets.adapt(
    ds_id,
    column_mapping={"prompt": "instruction", "completion": "output",
                    "context": ["input"]},
    job_specification={"max_rows": 1109})
print("ADAPT RUN:", json.dumps(run.model_dump(), default=str)[:600])
json.dump(run.model_dump(), open("evaluation/adapt_run_v3.json", "w"), default=str, indent=1)
out_id = run.model_dump().get("dataset_id") or run.model_dump().get("id")
print("output dataset_id:", out_id)
open("datasets/adaption_v3_output_id.txt", "w").write(str(out_id))
# poll status
for i in range(60):
    s = client.datasets.get_status(out_id)
    d = s.model_dump()
    print(f"poll {i}: status={d.get('status')} rows={d.get('row_count')}")
    if d.get("status") in ("succeeded", "completed", "failed", "error"):
        break
    time.sleep(60)
json.dump(d, open("evaluation/adapt_run_v3_status.json", "w"), default=str, indent=1)
print("final:", d.get("status"))
