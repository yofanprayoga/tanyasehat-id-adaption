"""Retry SDK smoke test with timeout=120, max_retries=3 (read-only)."""
from dotenv import load_dotenv
load_dotenv()
from adaption import Adaption
client = Adaption(timeout=120.0, max_retries=3)
print("client created (timeout=120, max_retries=3)")
ds = client.datasets.list()
print("datasets.list OK, count:", len(ds.datasets))
for d in ds.datasets:
    print(" -", d.dataset_id if hasattr(d, 'dataset_id') else d)
