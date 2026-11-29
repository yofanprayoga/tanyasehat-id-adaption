from dotenv import load_dotenv
load_dotenv()
from adaption import Adaption
client = Adaption(timeout=120.0)
# Adapt output dataset
adapt_id = "49970da2-25ab-42d2-b365-7042857723ee"
st = client.datasets.get_status(adapt_id)
print(f"ADAPT dataset {adapt_id[:8]}: status={st.status} row_count={st.row_count}")
# Invent dataset
invent_id = open("datasets/adaption_invent_dataset_id.txt").read().strip()
st2 = client.datasets.get_status(invent_id)
print(f"INVENT dataset {invent_id[:8]}: status={st2.status} row_count={st2.row_count}")
