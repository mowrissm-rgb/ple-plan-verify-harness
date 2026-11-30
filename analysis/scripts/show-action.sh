#!/usr/bin/env bash
# Prints the full text of agent actions by log line number, decoded, capped. Usage: show-action.sh <run-name> <line> [chars]
r="$HOME/ple/runs/${1:?run name}"
t=$(ls -d "$r"/attempt*/jobs/dev/*__*/ | head -1)
sed -n "${2:?line}p" "$t/agent/plan-verify.txt" | python3 -c "
import sys, json, re
s = sys.stdin.read().strip()
m = re.search(r'\{.*\}', s)
try:
    d = json.loads(m.group(0)); s = d.get('command') or d.get('path') or s
except Exception:
    pass
print(s[: int(sys.argv[1])])
" "${3:-1200}"
