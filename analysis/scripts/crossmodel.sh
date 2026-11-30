#!/usr/bin/env bash
# Cross-model comparison: runs the given tasks once per model with FREE_MODELS pinned to that single model
# (no failover), original prompts, CALL_BUDGET=60. Logs to ablations.csv as model-<model>.
# Usage: bash crossmodel.sh "<model1,model2,...>" <task> [<task> ...]
set -uo pipefail
models="${1:?comma-separated models}"; shift
S=/mnt/d/ple-harness/scripts
FULL="gemini-3.8-flash,gemini-3.7-flash,gemini-3.6-flash,gemini-3.5-flash,gemini-3.1-flash-lite,gemini-3.5-flash-lite"
bash $S/set-env-key.sh BUDGET_HINTS 0 >/dev/null
bash $S/set-env-key.sh PLANNER_CALLS 0 >/dev/null
bash $S/set-env-key.sh CALL_BUDGET 60 >/dev/null
IFS=',' read -ra ms <<< "$models"
for m in "${ms[@]}"; do
  bash $S/set-env-key.sh FREE_MODELS "$m" >/dev/null
  for task in "$@"; do
    echo "=== $(date -Is) model=$m task=$task"
    bash $S/ablate.sh "$task" "model-$m"
  done
done
bash $S/set-env-key.sh FREE_MODELS "$FULL" >/dev/null
echo "=== done $(date -Is); FREE_MODELS restored to the full failover list"
