#!/usr/bin/env bash
cp /mnt/d/ple-harness/my-harness/serve.py ~/my-harness/serve.py
python3 -m py_compile ~/my-harness/serve.py && echo compiled
export PATH="$HOME/.local/bin:$PATH"; cd ~/my-harness
echo "== claude path, prefinish on";  uv run --no-project --with-requirements requirements.txt python /mnt/d/ple-harness/scripts/test-claude-path.py 1 2>&1 | tail -9
echo "== failover pool tests (unchanged behaviour)"; uv run --no-project --with-requirements requirements.txt python /mnt/d/ple-harness/scripts/test-failover.py 2>&1 | tail -4
echo "== register flow tests"; for args in "1 1" "0 0"; do uv run --no-project --with-requirements requirements.txt python /mnt/d/ple-harness/scripts/test-register-flow.py $args 2>&1 | tail -1; done