#!/usr/bin/env bash
# Waits until 08:05 UTC (free-quota reset + 5 min), checks the model answers, then runs the pinned cross-model batch.
# Usage: wait-then-run.sh <model> <task1> [task2 ...]
# One-shot, lives only while this process runs (no scheduled task is created).
set -uo pipefail
MODEL="${1:?model}"; shift
now=$(date -u +%s)
target=$(date -u -d "today 08:05" +%s)
[ "$now" -ge "$target" ] && target=$now
echo "now $(date -u '+%F %H:%M') UTC; waiting $(( (target - now) / 60 )) min for the quota reset"
sleep $(( target - now ))
# check the quota is back (up to 90 minutes, once every 5 minutes)
for i in $(seq 1 18); do
  out=$(python3 /mnt/d/ple-harness/scripts/probe-gemma.py "$MODEL" 2>&1 | head -1)
  echo "$(date -u '+%H:%M') probe: $out"
  case "$out" in *"HTTP 200"*) break ;; esac
  sleep 300
done
case "$out" in *"HTTP 200"*) ;; *) echo "quota still not back after 90 min; not running"; exit 1 ;; esac
bash /mnt/d/ple-harness/scripts/crossmodel.sh "$MODEL" "$@"
