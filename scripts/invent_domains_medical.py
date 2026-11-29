import json
from dotenv import load_dotenv
load_dotenv()
from adaption import Adaption
client = Adaption(timeout=120.0)
domains = client.datasets.invent_domains()
d = domains.model_dump()
for dom in d["domains"]:
    if "medic" in dom["code"].lower() or "health" in dom["code"].lower():
        print("DOMAIN:", dom["code"], "-", dom["title"])
        for sub in dom.get("subdomains", []):
            print("   sub:", sub["code"], "-", sub["title"])
