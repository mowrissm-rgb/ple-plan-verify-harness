#!/usr/bin/env bash
# Waits until 08:05 UTC (free-quota reset + 5 min), probes the model, then runs the prefinish batch.
# Usage: wait-then-prefinish.sh <model> <task1> [task2 ...]    (one-shot; no scheduled task is created)
set -uo pipefail
MODEL="${1:?model}"; shift
now=$(date -u +%s); target=$(date -u -d "today 08:05" +%s)
[ "$now" -ge "$target" ] && target=$now
echo "now $(date -u '+%F %H:%M') UTC; waiting $(( (target - now) / 60 )) min for the quota reset"
sleep $(( target - now ))
for i in $(seq 1 18); do
  out=$(python3 /mnt/d/ple-harness/scripts/probe-gemma.py "$MODEL" 2>&1 | head -1)
  echo "$(date -u '+%H:%M') probe: ${out:0:80}"
  case "$out" in *"HTTP 200"*) break ;; esac
  sleep 300
done
case "$out" in *"HTTP 200"*) ;; *) echo "quota still not back after 90 min; not running"; exit 1 ;; esac
bash /mnt/d/ple-harness/scripts/prefinish-run.sh "$MODEL" "$@"