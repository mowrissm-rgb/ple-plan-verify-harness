#!/usr/bin/env bash
# Creates results-log.csv with the first (already finished) run, then dry-runs the queue parser.
set -euo pipefail
LOG=/mnt/d/ple-harness/results-log.csv
if [ ! -f "$LOG" ]; then
  echo "date_utc,task,score,status,seconds,model_calls,input_tokens,cached_tokens,output_tokens,failover_switches,quota_exhausted,run_dir" > "$LOG"
  echo "2026-11-28T04:00:01Z,wind-diaphragm-shear,0.0,ok,379,58,742625,420353,7716,7,0,plan-verify-20261128-035215" >> "$LOG"
fi
bash -n /mnt/d/ple-harness/scripts/daily-run.sh && echo "daily-run.sh: syntax OK"
cat "$LOG"
echo "--- dry run (max 0 tasks):"
bash /mnt/d/ple-harness/scripts/daily-run.sh 0
