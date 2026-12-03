"""Unattended pipeline for the remaining pre-registered work (docs/HANDOFF.md). Launched detached by
scripts/run_pipeline.sh; resumed by scripts/restart.sh; progress via scripts/status.sh.

    python experiments/pipeline.py --cutoff 2026-12-04T21:38:00-05:00 [--dry-run]

- Idempotent and resumable: stage statuses live in experiments/pipeline/state.json; a finished stage is never rerun;
  completed runs (folder with metrics.csv) are never retrained.
- Stages come from experiments/pipeline_stages.py, re-imported at every stage boundary (stages can be appended while
  this runs). Rules come only from the locked pre-registrations.
- Training: two runs at a time via experiments/run_queue.py (caffeinate -i, retry a failed run once, then log and
  continue). The queue started before this pipeline (fit_queue_main.json) is adopted: the pipeline waits for it, and
  only if that runner is gone with runs still missing does it resume them itself.
- Hard stop: no training run is launched at or after --cutoff; anything left is reported as not completed.
- After each stage: git commit of its outputs (+ state), then push (failures are logged, not fatal).
"""
import argparse
import importlib
import json
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "experiments" / "runs"
PDIR = ROOT / "experiments" / "pipeline"
STATE = PDIR / "state.json"
PIDFILE = PDIR / "pipeline.pid"
LOGS = PDIR / "logs"
PY = str(ROOT / ".venv" / "bin" / "python")
sys.path.insert(0, str(ROOT / "experiments"))


def now():
    return datetime.now().astimezone()


def log(msg):
    print(f"[{now().isoformat(timespec='seconds')}] {msg}", flush=True)


class Ctx:
    def __init__(self, cutoff, state, dry):
        self.cutoff, self.state, self.dry = cutoff, state, dry

    def save(self):
        self.state["heartbeat"] = now().isoformat(timespec="seconds")
        (PDIR / "state_dryrun.json" if self.dry else STATE).write_text(json.dumps(self.state, indent=1))

    def complete(self, name):
        return (RUNS / name / "metrics.csv").exists()

    def run_paths(self, names):
        out = []
        for n in names:
            if self.complete(n):
                out += [f"experiments/runs/{n}"] + [str(p.relative_to(ROOT)) for p in RUNS.glob(f"{n}*.log")]
        return out

    def past_cutoff(self):
        return now() >= self.cutoff

    def queue_alive(self, models):
        pat = "experiments/run_queue.py --models " + " ".join(models)
        return subprocess.run(["pgrep", "-f", pat], capture_output=True).returncode == 0

    def run_queue(self, models, status, protocol="validation", tag_format="fit_seed{seed}", seeds=None):
        if self.past_cutoff():
            log(f"cutoff passed: not launching {models}")
            return
        args = [PY, "-u", "experiments/run_queue.py", "--models", *models, "--status", status,
                "--protocol", protocol, "--tag-format", tag_format, "--deadline", self.cutoff.isoformat(),
                "--retry-once"]
        if seeds:
            args += ["--seeds", *map(str, seeds)]
        log("launch: " + " ".join(args[2:]))
        if self.dry:
            return
        with open(LOGS / f"queue_{'_'.join(models)}_{protocol}.out", "a") as f:
            subprocess.run(args, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT)

    def wait_queue(self, models, until_complete):
        """Wait for the adopted queue; resume it ourselves only if its runner is gone and runs are missing."""
        while not all(self.complete(n) for n in until_complete):
            if self.queue_alive(models):
                if self.dry:
                    log(f"dry-run: adopted queue {models} is alive; would wait")
                    return
                self.save()
                time.sleep(120)
                continue
            if self.past_cutoff():
                log("cutoff passed while waiting; not resuming the queue")
                return
            log(f"adopted queue {models} not running and runs missing: resuming it")
            self.run_queue(models, status="experiments/runs/fit_queue_main.json")
            if self.dry or not self.queue_alive(models):
                return

    def run_cmd(self, args, name):
        log(f"run: {' '.join(args)}")
        if self.dry:
            return 0
        with open(LOGS / f"{name}.log", "a") as f:
            return subprocess.run([PY, "-W", "ignore", *args], cwd=ROOT, stdout=f, stderr=subprocess.STDOUT,
                                  env=dict(os.environ, OMP_NUM_THREADS="4")).returncode

    def commit(self, paths, msg):
        if self.dry:
            log(f"dry-run: would commit {len(paths)} paths: {msg}")
            return
        paths = [p for p in dict.fromkeys(paths + ["experiments/pipeline/state.json", "experiments/pipeline/logs"])
                 if (ROOT / p).exists()]
        for attempt in range(5):
            r1 = subprocess.run(["git", "add", "-A", "--", *paths], cwd=ROOT, capture_output=True, text=True)
            pts = [str(p.relative_to(ROOT)) for d in paths for p in (ROOT / d).rglob("model.pt")] if paths else []
            r2 = subprocess.run(["git", "add", "-f", "--", *pts], cwd=ROOT, capture_output=True, text=True) \
                if pts else r1
            r3 = subprocess.run(["git", "commit", "-q", "-m", msg + "\n\nCommitted automatically by "
                                 "experiments/pipeline.py.\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"],
                                cwd=ROOT, capture_output=True, text=True)
            if r1.returncode == r2.returncode == 0 and r3.returncode in (0, 1):
                break
            log(f"commit attempt {attempt + 1} failed: {r1.stderr} {r2.stderr} {r3.stderr}")
            time.sleep(30)
        p = subprocess.run(["git", "push", "-q", "origin", "main"], cwd=ROOT, capture_output=True, text=True)
        log("pushed" if p.returncode == 0 else f"push failed (not fatal): {p.stderr.strip()}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cutoff", required=True)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    cutoff = datetime.fromisoformat(a.cutoff)
    PDIR.mkdir(parents=True, exist_ok=True)
    LOGS.mkdir(parents=True, exist_ok=True)
    if not a.dry_run:
        if PIDFILE.exists():
            old = int(PIDFILE.read_text())
            if old != os.getpid() and subprocess.run(["kill", "-0", str(old)], capture_output=True).returncode == 0:
                sys.exit(f"pipeline already running (pid {old})")
        PIDFILE.write_text(str(os.getpid()))
    state = json.loads(STATE.read_text()) if STATE.exists() else {"stages": {}}
    state.update({"cutoff": cutoff.isoformat(), "pid": os.getpid(), "last_start": now().isoformat(timespec="seconds"),
                  "finished": None})
    for st in state["stages"].values():          # a (re)start retries stages that ended "not completed"
        if st.get("status", "").startswith("not completed") or st.get("status") == "running":
            st["final"] = False
    ctx = Ctx(cutoff, state, a.dry_run)
    while True:
        import pipeline_stages
        stages = importlib.reload(pipeline_stages)
        state["planned_runs"] = getattr(stages, "planned_runs", lambda: [])()
        state["stage_order"] = [s[0] for s in stages.STAGES]
        todo = [s for s in stages.STAGES if not state["stages"].get(s[0], {}).get("final")]
        if not todo:
            break
        name, desc, fn = todo[0]
        log(f"stage {name}: {desc}")
        state["current"] = name
        state["stages"][name] = {"status": "running", "description": desc, "start": now().isoformat(timespec="seconds")}
        ctx.save()
        try:
            status, paths = fn(ctx)
        except Exception as e:  # a stage error is recorded, never silently retried with different rules
            status, paths = f"not completed: error {type(e).__name__}: {e}", []
        log(f"stage {name}: {status}")
        state["stages"][name].update({"status": status, "end": now().isoformat(timespec="seconds"), "final": True})
        ctx.save()
        if a.dry_run:
            break
        ctx.commit(paths, f"Pipeline stage {name}: {status[:120]}")
    state.update({"current": None, "finished": now().isoformat(timespec="seconds")})
    ctx.save()
    if not a.dry_run:
        ctx.commit([], "Pipeline finished")
        PIDFILE.unlink(missing_ok=True)
    log("pipeline finished")


if __name__ == "__main__":
    main()
