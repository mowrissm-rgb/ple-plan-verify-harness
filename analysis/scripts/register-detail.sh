#!/usr/bin/env bash
# What did the register step do, and what did the grader say about the roof-deck parse failure? (no task text)
d=$(ls -d ~/ple/runs/plan-verify-20261130-083*/attempt*/jobs/dev/roof-deck-design__*/ 2>/dev/null | head -1)
[ -z "$d" ] && d=$(ls -dt ~/ple/runs/plan-verify-*/attempt*/jobs/dev/roof-deck-design__*/ | head -1)
echo "run: $d"
python3 - "$d" <<'PY'
import json, glob, sys
d = json.load(open(glob.glob(sys.argv[1] + "/verifier/metrics.json")[0]))
for k in ("parse_errors", "package_errors", "unparseable", "exec_status"):
    if k in d: print(k, "=", str(d[k])[:400])
PY
echo "--- actions after the register step started"
awk '/register step/{f=1} f' $d/agent/plan-verify.txt | grep -E '^(write_file|exec|harness)' | cut -c1-210 | head -30