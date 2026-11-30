#!/usr/bin/env bash
# Copies the edited serve.py into the WSL repo, writes the free-quota env into submission.yaml,
# and syntax-checks the harness. Usage: bash sync-harness.sh
set -euo pipefail
export PATH="$HOME/.local/bin:$PATH"
cp /mnt/d/ple-harness/my-harness/serve.py "$HOME/my-harness/serve.py"
cd "$HOME/my-harness"
python3 -m py_compile serve.py && echo "serve.py: syntax OK"
rm -rf __pycache__
if ! grep -q '^env:' submission.yaml; then
  cat >> submission.yaml <<'EOF'
env:
  FREE_MODELS: "gemini-3.8-flash,gemini-3.7-flash,gemini-3.6-flash,gemini-3.5-flash,gemini-3.1-flash-lite,gemini-3.5-flash-lite"
  CALL_BUDGET: "60"
  MAX_FIX_ROUNDS: "1"
EOF
fi
grep -v '^#' submission.yaml
