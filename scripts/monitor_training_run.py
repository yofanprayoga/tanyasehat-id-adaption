#!/usr/bin/env python3
"""Poll the AutoScientist training run and report ONLY meaningful changes.
Run ID: 018bc465-bcf0-4700-a8e1-0cbde6b4895e
Compares the fresh snapshot against evaluation/training_run_status_prev.json
and prints a one-line verdict: CHANGED (with details) or UNCHANGED.
"""
import json
import os
import subprocess
import sys

SNAP = "evaluation/training_run_status.json"
PREV = "evaluation/training_run_status_prev.json"

def main():
    if os.path.exists(SNAP):
        os.replace(SNAP, PREV)
    r = subprocess.run(
        [sys.executable, "scripts/check_training_run.py"],
        capture_output=True, text=True,
        env={**os.environ, "NO_PROXY": "", "no_proxy": ""},
    )
    if r.returncode != 0:
        print("ERROR: check script failed")
        print(r.stderr[-2000:])
        return
    new = json.load(open(SNAP, encoding="utf-8"))
    old = json.load(open(PREV, encoding="utf-8")) if os.path.exists(PREV) else {}
    changes = []
    for key in ("status", "iterations_completed", "best_win_rate",
                "download_available", "error", "completed_at"):
        if new.get(key) != old.get(key):
            changes.append(f"{key}: {old.get(key)} -> {new.get(key)}")
    if changes:
        print("CHANGED: " + "; ".join(changes))
        print(json.dumps(new, indent=2, ensure_ascii=False))
    else:
        print(f"UNCHANGED: status={new.get('status')} "
              f"iterations={new.get('iterations_completed')}/{new.get('max_iterations')} "
              f"best_win_rate={new.get('best_win_rate')}")

if __name__ == "__main__":
    main()
