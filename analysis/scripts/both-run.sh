#!/usr/bin/env bash
# Runs the tasks once each with PREFINISH_CHECK=1 and REGISTER_STEP=1 (15 of 60 calls reserved), pinned to one model. Logs as both-<model>.
# Usage: bash both-run.sh <model> <task> [<task> ...]
set -uo pipefail
m="${1:?model}"; shift
S=/mnt/d/ple-harness/scripts
FULL="gemini-3.8-flash,gemini-3.7-flash,gemini-3.6-flash,gemini-3.5-flash,gemini-3.1-flash-lite,gemini-3.5-flash-lite"
cp /mnt/d/ple-harness/my-harness/serve.py "$HOME/my-harness/serve.py"
bash $S/set-env-key.sh BUDGET_HINTS 0 >/dev/null
bash $S/set-env-key.sh PLANNER_CALLS 0 >/dev/null
bash $S/set-env-key.sh CALL_BUDGET 60 >/dev/null
bash $S/set-env-key.sh PREFINISH_CHECK 1 >/dev/null
bash $S/set-env-key.sh REGISTER_STEP 1 >/dev/null
bash $S/set-env-key.sh REGISTER_RESERVE 15 >/dev/null
bash $S/set-env-key.sh FREE_MODELS "$m" >/dev/null
for task in "$@"; do
  echo "=== $(date -Is) model=$m task=$task prefinish=1 register_step=1"
  bash $S/ablate.sh "$task" "both-$m"
done
bash $S/set-env-key.sh PREFINISH_CHECK 0 >/dev/null
bash $S/set-env-key.sh REGISTER_STEP 0 >/dev/null
bash $S/set-env-key.sh FREE_MODELS "$FULL" >/dev/null
echo "=== done $(date -Is); both steps back to 0, FREE_MODELS restored"