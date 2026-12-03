#!/bin/zsh
# Read-only status: stage, runs done/total, ETA, failures, last commit. Never starts or stops anything.
cd "$(dirname "$0")/.." || exit 1
.venv/bin/python - <<'PY'
import glob, json, os, statistics, datetime as dt
s = json.load(open("experiments/pipeline/state.json")) if os.path.exists("experiments/pipeline/state.json") else {}
pid = s.get("pid"); alive = bool(pid) and os.system(f"kill -0 {pid} 2>/dev/null") == 0
plan = s.get("planned_runs", []); done = [r for r in plan if os.path.exists(f"experiments/runs/{r}/metrics.csv")]
q = [v for f in glob.glob("experiments/runs/fit_queue_*.json") for v in json.load(open(f)).values() if isinstance(v, dict)]
fails = [v for v in q if v.get("state") == "FAILED"]; walls = [v["wall_min"] for v in q if v.get("wall_min")][-12:]
eta = (len(plan) - len(done)) * statistics.median(walls) / 2 / 60 if walls and plan else float("nan")
print(f"pipeline: {'RUNNING' if alive else 'NOT RUNNING'} (pid {pid}); stage: {s.get('current')}; finished: {s.get('finished')}")
print(f"runs done: {len(done)}/{len(plan)}; ETA for remaining runs ~{eta:.1f} h; cutoff {s.get('cutoff')}; heartbeat {s.get('heartbeat')}")
print("stages: " + "; ".join(f"{k}: {v.get('status')}" for k, v in s.get("stages", {}).items()))
print(f"failed runs: {len(fails)}")
PY
git log -1 --format='last commit: %h %ad %s' --date=format:'%Y-%m-%d %H:%M'
