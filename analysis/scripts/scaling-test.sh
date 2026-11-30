#!/usr/bin/env bash
# Call-budget scaling test with the original prompts: runs one task at several CALL_BUDGET values,
# logs each to ablations.csv as scale-<budget>, then restores CALL_BUDGET=60.
# Usage: bash scaling-test.sh <task> <budget> [<budget> ...]
set -uo pipefail
task="${1:?task}"; shift
S=/mnt/d/ple-harness/scripts
bash $S/set-env-key.sh BUDGET_HINTS 0 >/dev/null
bash $S/set-env-key.sh PLANNER_CALLS 0 >/dev/null
for b in "$@"; do
  bash $S/set-env-key.sh CALL_BUDGET "$b" >/dev/null
  echo "=== $(date -Is) $task budget=$b"
  bash $S/ablate.sh "$task" "scale-$b"
done
bash $S/set-env-key.sh CALL_BUDGET 60 >/dev/null
echo "=== done $(date -Is); CALL_BUDGET restored to 60"
