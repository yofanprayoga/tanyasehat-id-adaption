"""Download the Adapt v3 output dataset."""
import os
from dotenv import load_dotenv
load_dotenv()
from adaption import Adaption

client = Adaption(timeout=120.0)
out_id = open("datasets/adaption_v3_output_id.txt").read().strip()
print("output dataset_id:", out_id)
resp = client.datasets.download(out_id, file_format="jsonl")
data = resp.read()
open("datasets/adapted_v3.jsonl", "wb").write(data)
print("downloaded bytes:", len(data))
