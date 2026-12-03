#!/usr/bin/env bash
# Regression proof: the new test must FAIL on the old submitted serve.py (commit 63a9b8b) and PASS on the fixed one.
export PATH="$HOME/.local/bin:$PATH"
rm -rf /tmp/oldpv && mkdir /tmp/oldpv
cd ~/my-harness && git show 63a9b8b:serve.py > /tmp/oldpv/serve.py && cp taskbridge.py /tmp/oldpv/
echo "== old submitted serve.py (expect a FAIL)"
PV_DIR=/tmp/oldpv uv run --no-project --with-requirements requirements.txt --with openpyxl python /mnt/d/ple-harness/scripts/test-pv-check-flow.py 2>&1 | grep -E "^(PASS|FAIL)" 
echo "== fixed serve.py (expect all PASS)"
uv run --no-project --with-requirements requirements.txt --with openpyxl python /mnt/d/ple-harness/scripts/test-pv-check-flow.py 2>&1 | grep -E "^(PASS|FAIL)|all plan-verify"
rm -rf /tmp/oldpv ~/my-harness/__pycache__