"""Run Adapt on the v4 base (TAHAP 2). Execute ONLY after the credit gate
passes (evaluation/adapt_estimate_v4.json + training 190 <= 250 credits,
final remaining >= 400). Mirrors scripts/run_adapt_v3.py."""
import json, time
from dotenv import load_dotenv
load_dotenv()
from adaption import Adaption

client = Adaption(timeout=120.0)
ds_id = open("datasets/adaption_v4_base_id.txt").read().strip()
print("input dataset_id:", ds_id)
run = client.datasets.adapt(
    ds_id,
    column_mapping={"prompt": "instruction", "completion": "output",
                    "context": ["input"]},
    job_specification={"max_rows": 1156})
print("ADAPT RUN:", json.dumps(run.model_dump(), default=str)[:600])
json.dump(run.model_dump(), open("evaluation/adapt_run_v4.json", "w"), default=str, indent=1)
out_id = run.model_dump().get("dataset_id") or run.model_dump().get("id")
print("output dataset_id:", out_id)
open("datasets/adaption_v4_output_id.txt", "w").write(str(out_id))
# poll status (v3 took ~16 min; allow up to 60 min)
for i in range(60):
    s = client.datasets.get_status(out_id)
    d = s.model_dump()
    print(f"poll {i}: status={d.get('status')} rows={d.get('row_count')}", flush=True)
    if d.get("status") in ("succeeded", "completed", "failed", "error"):
        break
    time.sleep(60)
json.dump(d, open("evaluation/adapt_run_v4_status.json", "w"), default=str, indent=1)
print("final:", d.get("status"))
