import json
from dotenv import load_dotenv
load_dotenv()
from adaption import Adaption
client = Adaption(timeout=120.0)

# List available domains (to pick the right one for medical/health)
try:
    domains = client.datasets.invent_domains()
    print("invent_domains:", json.dumps(domains.model_dump(), default=str)[:1500])
except Exception as e:
    print("invent_domains FAILED:", type(e).__name__, str(e)[:300])
