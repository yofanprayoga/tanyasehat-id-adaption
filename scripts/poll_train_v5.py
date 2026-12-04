"""Resilient poller for the v5 training run (TRACK B).
Mirrors scripts/poll_train_v4.py: the SDK wait_for_completion dies on a
single httpx ReadTimeout; this loop retries forever (up to 4h total) and
only exits on a terminal run status. Run id is read from
evaluation/training_run_v5_id.txt (written by scripts/train_v5.py).
Run: NO_PROXY="" no_proxy="" setsid .venv/bin/python scripts/poll_train_v5.py
Writes evaluation/training_run_v5_final.json on completion; on success with
download_available, downloads the artifact to
evaluation/trained_model_<shortid>.bin + sha256 and records it in the JSON.
Log: redirect stdout to evaluation/poll_train_v5.log when backgrounded."""
import hashlib
import json
import time
from dotenv import load_dotenv
load_dotenv()
from adaption import Adaption

RUN_ID = open("evaluation/training_run_v5_id.txt").read().strip()
SHORT = RUN_ID.split("-")[0]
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
        if st in ("succeeded", "completed") and d.get("download_available"):
            try:
                resp = client.autoscientist.download(RUN_ID)
                path = f"evaluation/trained_model_{SHORT}.bin"
                data = resp.read()
                open(path, "wb").write(data)
                sha = hashlib.sha256(data).hexdigest()
                d["model_artifact"] = {"file": path, "bytes": len(data), "sha256": sha}
                print(f"[{time.strftime('%H:%M:%S')}] artifact downloaded: {path} bytes={len(data)} sha256={sha}", flush=True)
            except Exception as e:
                print(f"[{time.strftime('%H:%M:%S')}] artifact download FAILED ({type(e).__name__}): {str(e)[:200]}", flush=True)
                d["model_artifact"] = {"error": f"{type(e).__name__}: {str(e)[:200]}"}
        json.dump(d, open("evaluation/training_run_v5_final.json", "w"), default=str, indent=1)
        print(f"FINAL: status={st} best_win_rate={wr}", flush=True)
        break
    if time.time() > DEADLINE:
        json.dump(d, open("evaluation/training_run_v5_final.json", "w"), default=str, indent=1)
        print(f"TIMEOUT after 4h: status={st} best_win_rate={wr}", flush=True)
        break
    time.sleep(300)  # poll every 5 min
