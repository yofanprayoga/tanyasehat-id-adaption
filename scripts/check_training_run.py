#!/usr/bin/env python3
"""Check the status of the AutoScientist training run launched by Jon (web app).
Run ID: 018bc465-bcf0-4700-a8e1-0cbde6b4895e
Writes a JSON snapshot to evaluation/training_run_status.json
"""
import json
from dotenv import load_dotenv
load_dotenv()
from adaption import Adaption

RUN_ID = "018bc465-bcf0-4700-a8e1-0cbde6b4895e"

def main():
    client = Adaption(timeout=120.0)
    run = client.autoscientist.get(RUN_ID)
    snap = {
        "run_id": RUN_ID,
        "status": getattr(run, "status", None),
        "model": getattr(run, "model", None),
        "dataset_id": getattr(run, "dataset_id", None),
        "created_at": str(getattr(run, "created_at", None)),
        "completed_at": str(getattr(run, "completed_at", None)),
        "iterations_completed": getattr(run, "iterations_completed", None),
        "max_iterations": getattr(run, "max_iterations", None),
        "target_win_rate": getattr(run, "target_win_rate", None),
        "best_win_rate": getattr(run, "best_win_rate", None),
        "best_hyperparams": getattr(run, "best_hyperparams", None),
        "download_available": getattr(run, "download_available", None),
        "error": getattr(run, "error", None),
    }
    print(json.dumps(snap, indent=2, ensure_ascii=False, default=str))
    with open("evaluation/training_run_status.json", "w", encoding="utf-8") as f:
        json.dump(snap, f, indent=2, ensure_ascii=False, default=str)

if __name__ == "__main__":
    main()
