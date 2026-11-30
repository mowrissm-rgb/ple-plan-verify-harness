#!/usr/bin/env bash
export PATH="$HOME/.local/bin:$PATH"
echo "pre-finish check on the real roof-deck zip from the register run:"
uv run --no-project --with openpyxl python /mnt/d/ple-harness/scripts/check-real-zips.py 20261130-083116 2>&1 | cut -c1-260
pkill -f "^sleep infinity"; pkill -f "^bash /mnt/d/ple-harness/scripts/memwatch.sh"
echo "helpers stopped"; grep -E "REGISTER_STEP|PREFINISH_CHECK|CALL_BUDGET" ~/my-harness/submission.yaml
grep FREE_MODELS ~/my-harness/submission.yaml | grep -c "gemini-3.8-flash,gemini-3.7-flash"