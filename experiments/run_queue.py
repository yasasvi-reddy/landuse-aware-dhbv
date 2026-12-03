"""Resumable queue of validation-protocol training runs (items 7 and 9; tags prereg-item7-v1, prereg-item9-v1).

    python experiments/run_queue.py --models A --status experiments/runs/fit_queue_A.json
    python experiments/run_queue.py --models S Ss St B Bs Bt --status experiments/runs/fit_queue_main.json

Runs model-major in the given order, seeds 111111..101010, `--protocol validation`, tag fit_seed<seed>, two at a time
(--workers). Each run is wrapped in `caffeinate -i` and `/usr/bin/time -l` (peak memory) and logs to
experiments/runs/model_<X>_fit_seed<seed>.log. Resumable: a run whose folder has metrics.csv is skipped; a folder
without it (interrupted) is removed and the run restarts from scratch (training is deterministic per seed). If a run
fails, no new runs are started. Status (start/end, wall minutes, peak RSS, exit code) goes to --status as JSON.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "experiments" / "runs"
SEEDS = [111111, 222222, 333333, 444444, 555555, 666666, 777777, 888888, 999999, 101010]
PY = sys.executable


def now():
    return datetime.now().isoformat(timespec="seconds")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", required=True)
    ap.add_argument("--seeds", nargs="+", type=int, default=SEEDS)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--status", required=True)
    a = ap.parse_args()
    status_path = ROOT / a.status
    status = json.loads(status_path.read_text()) if status_path.exists() else {}
    jobs = [(m, s) for m in a.models for s in a.seeds]
    running, failed = {}, False

    def save():
        status_path.write_text(json.dumps(status, indent=1))

    def launch(m, s):
        name = f"model_{m}_fit_seed{s}"
        run = RUNS / name
        if (run / "metrics.csv").exists():
            status.setdefault(name, {})["state"] = "done (skipped, already complete)"
            return None
        if run.exists():
            shutil.rmtree(run)
            status.setdefault(name, {})["restarted_after_interruption"] = now()
        log = open(RUNS / f"{name}.log", "w")
        env = dict(os.environ, OMP_NUM_THREADS="4")
        cmd = ["caffeinate", "-i", "/usr/bin/time", "-l", PY, "-W", "ignore", "-u", "experiments/train.py",
               "--model", m, "--tag", f"fit_seed{s}", "--seed", str(s), "--protocol", "validation"]
        p = subprocess.Popen(cmd, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, env=env)
        status[name] = {**status.get(name, {}), "state": "running", "start": now(), "t0": time.time()}
        save()
        return name, p, log

    while jobs or running:
        while jobs and len(running) < a.workers and not failed:
            m, s = jobs.pop(0)
            r = launch(m, s)
            if r:
                running[r[0]] = (r[1], r[2])
        if failed and not running:
            break
        if failed:
            jobs.clear()
        for name, (p, log) in list(running.items()):
            if p.poll() is None:
                continue
            log.close()
            text = (RUNS / f"{name}.log").read_text()
            rss = re.search(r"(\d+)\s+maximum resident set size", text)
            st = status[name]
            st.update({"state": "done" if p.returncode == 0 else "FAILED", "end": now(), "exit_code": p.returncode,
                       "wall_min": round((time.time() - st.pop("t0")) / 60, 1),
                       "peak_rss_gb": round(int(rss.group(1)) / 2 ** 30, 2) if rss else None})
            failed |= p.returncode != 0
            del running[name]
            save()
        time.sleep(20)
    status["_queue"] = {"finished": now(), "failed": failed}
    save()


if __name__ == "__main__":
    main()
