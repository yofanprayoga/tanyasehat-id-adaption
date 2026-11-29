import time
from dotenv import load_dotenv
load_dotenv()
from adaption import Adaption
client = Adaption(timeout=120.0)
dataset_id = open("datasets/adaption_seed_dataset_id.txt").read().strip()
for i in range(40):
    st = client.datasets.get_status(dataset_id)
    print(f"poll {i}: status={st.status} row_count={st.row_count}")
    if st.status == "failed":
        print("FAILED:", st.error_data)
        break
    if st.row_count is not None:
        print(f"INGESTED: {st.row_count} rows")
        break
    time.sleep(10)
