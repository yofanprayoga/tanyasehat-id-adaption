"""Resilient poller for the v4 training run (TAHAP 2, STEP 3).
The SDK wait_for_completion dies on a single httpx ReadTimeout; this loop
retries forever (up to 4h total) and only exits on a terminal run status.
Run: NO_PROXY="" no_proxy="" .venv/bin/python scripts/poll_train_v4.py
Writes evaluation/training_run_v4_final.json on completion."""
import json, time
from dotenv import load_dotenv
load_dotenv()
from adaption import Adaption

RUN_ID = "153630fe-8abf-4fa3-8e25-8a565f15bbb0"
DEADLINE = time.time() + 4 * 3600  # 4h from start

client = Adaption(timeout=120.0)
last = None
while True:
    try:
        r = client.autoscientist.get(RUN_ID)
        d = r.model_dump()
    except Exception as e:
        print(f"[{time.strftime('%H:%M:%S')}] poll error ({type(e).__name__}), retrying in 60s: {str(e)[:120]}", flush=True)
        time.sleep(60)
        continue
    st = d.get("status")
    it = d.get("iterations_completed")
    wr = d.get("best_win_rate")
    if (st, it, wr) != last:
        print(f"[{time.strftime('%H:%M:%S')}] status={st} iter={it}/{d.get('max_iterations')} best_win_rate={wr} error={d.get('error')}", flush=True)
        last = (st, it, wr)
    if st in ("succeeded", "completed", "failed", "error", "cancelled"):
        json.dump(d, open("evaluation/training_run_v4_final.json", "w"), default=str, indent=1)
        print(f"FINAL: status={st} best_win_rate={wr}", flush=True)
        break
    if time.time() > DEADLINE:
        json.dump(d, open("evaluation/training_run_v4_final.json", "w"), default=str, indent=1)
        print(f"TIMEOUT after 4h: status={st} best_win_rate={wr}", flush=True)
        break
    time.sleep(300)  # poll every 5 min
