#!/usr/bin/env bash
cp /mnt/d/ple-harness/my-harness/serve.py ~/my-harness/serve.py
python3 -m py_compile ~/my-harness/serve.py && echo compiled
export PATH="$HOME/.local/bin:$PATH"
cd ~/my-harness
for args in "1 1" "1 0" "0 0"; do echo "== REGISTER_STEP PREFINISH_CHECK = $args"; uv run --no-project --with-requirements requirements.txt python /mnt/d/ple-harness/scripts/test-register-flow.py $args 2>&1 | grep -vE "^   log: (bash|plan)" | tail -8; done