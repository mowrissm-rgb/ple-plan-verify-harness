#!/usr/bin/env bash
# Sets the harness model for local runs and runs `kit check` (log goes to ~/kit-check.log).
set -uo pipefail
export PATH="$HOME/.local/bin:$HOME/google-cloud-sdk/bin:$PATH"
MODEL="${1:-gemini/gemini-3.8-flash}"
sed -i -E "s#^model_api:.*#model_api: ${MODEL}#" "$HOME/my-harness/submission.yaml"
grep -E '^(name|model_api):' "$HOME/my-harness/submission.yaml"
cd "$HOME/ple"
uv run python -m kit check "$HOME/my-harness" --env-file local.env 2>&1 | tee "$HOME/kit-check.log"
echo "exit: ${PIPESTATUS[0]}"
