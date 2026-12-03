#!/bin/zsh
# Resume everything: (re)launch the pipeline unless it is already running. Completed runs and finished stages are
# never redone; stages that ended "not completed" are retried (no training after the cutoff in run_pipeline.sh).
cd "$(dirname "$0")/.." || exit 1
pid=$(cat experiments/pipeline/pipeline.pid 2>/dev/null)
if [[ -n "$pid" ]] && kill -0 "$pid" 2>/dev/null; then echo "pipeline already running (pid $pid)"; exit 0; fi
exec scripts/run_pipeline.sh
