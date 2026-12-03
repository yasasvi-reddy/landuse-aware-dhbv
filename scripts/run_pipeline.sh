#!/bin/zsh
# Launch the unattended pipeline detached (own session via setsid, wrapped in caffeinate -dims). Safe to call twice:
# experiments/pipeline.py exits if another pipeline is already running. See docs/HANDOFF.md.
# HARD STOP: no training run is launched at or after this absolute time (also in docs/STATUS.md and docs/HANDOFF.md).
CUTOFF="2026-12-04T21:43:00-05:00"
cd "$(dirname "$0")/.." || exit 1
mkdir -p experiments/pipeline/logs
nohup .venv/bin/python -c 'import os, sys; os.setsid(); os.execvp(sys.argv[1], sys.argv[1:])' \
  caffeinate -dims .venv/bin/python -u experiments/pipeline.py --cutoff "$CUTOFF" \
  >> experiments/pipeline/pipeline.log 2>&1 < /dev/null &
echo "pipeline launched (pid $!), cutoff $CUTOFF; log: experiments/pipeline/pipeline.log"
