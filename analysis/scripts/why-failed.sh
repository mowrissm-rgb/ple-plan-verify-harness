#!/usr/bin/env bash
# For the newest N runs, prints the harness error lines (masked, trimmed). No task content.
set -uo pipefail
n="${1:-5}"
for run in $(ls -dt "$HOME"/ple/runs/*/ | head -"$n"); do
  t=$(ls -dt "$run"/attempt*/jobs/dev/*__*/ 2>/dev/null | head -1)
  [ -n "$t" ] || continue
  echo "=== $(basename "$run")"
  grep -h -E 'harness error|gave up|QuotaExhausted|quota used up|rate limited|busy|not available|switching|stop condition' "$t"/agent/serve.log "$t"/agent/plan-verify.txt 2>/dev/null \
    | sed -E 's/(AIza|AQ\.|hf_)[A-Za-z0-9_.-]{8,}/\1<masked>/g' | cut -c1-260 | sort | uniq -c | sort -rn | head -6
done
