"""Download the Invent dataset (200 rows) as JSONL."""
import json
from dotenv import load_dotenv
load_dotenv()
from adaption import Adaption
client = Adaption(timeout=120.0)
invent_id = open("datasets/adaption_invent_dataset_id.txt").read().strip()
print("downloading invent dataset ...")
resp = client.datasets.download(invent_id, file_format="jsonl")
resp.write_to_file("datasets/invented_200.jsonl")
print("saved datasets/invented_200.jsonl")
rows = [json.loads(l) for l in open("datasets/invented_200.jsonl", encoding="utf-8")]
print("rows:", len(rows))
print("cols:", sorted(rows[0].keys()))
print("first row instruction:", rows[0].get("instruction", "")[:120])
print("first row output head:", rows[0].get("output", rows[0].get("completion", ""))[:200].replace("\n", " | "))
