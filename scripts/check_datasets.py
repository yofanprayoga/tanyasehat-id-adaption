import os
from dotenv import load_dotenv
load_dotenv()
from adaption import Adaption
client = Adaption(timeout=60.0)
ds = client.datasets.list()
print("datasets:", ds.datasets)
print("next_cursor:", ds.next_cursor)
