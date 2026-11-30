#!/usr/bin/env bash
# Runs ONE dev task end to end on the local-only model and grades it.
# Usage: bash run-eval-one.sh <task-id> [model_api]
set -uo pipefail
export PATH="$HOME/.local/bin:$HOME/google-cloud-sdk/bin:$PATH"
TASK="${1:?task id}"
MODEL="${2:-gemini/gemini-3.5-flash}"
sed -i -E "s#^model_api:.*#model_api: ${MODEL}#" "$HOME/my-harness/submission.yaml"
cd "$HOME/ple"
echo "task=$TASK model=$MODEL start=$(date -Is)"
uv run python eval/run.py "$HOME/my-harness" --env-file local.env --tasks "$TASK" --trials 1 --attempts 1 2>&1 | tee "$HOME/eval-$TASK.log"
echo "exit: ${PIPESTATUS[0]}  end=$(date -Is)"
