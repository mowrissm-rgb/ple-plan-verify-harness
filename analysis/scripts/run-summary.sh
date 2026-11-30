#!/usr/bin/env bash
# Summarises the newest run: failover events, model usage, grader totals. Prints no task content.
set -uo pipefail
run=$(ls -dt "$HOME"/ple/runs/*/ | head -1)
t=$(ls -dt "$run"/attempt*/jobs/dev/*__*/ | head -1)
log="$t/agent/plan-verify.txt"
echo "run: $run"
echo "--- failover events in harness log:"
grep -E 'switching model|quota used up|rate limited|busy|model not available|all models cooling|rejected thought signature' "$log" | cut -c1-170 | sort | uniq -c | sort -rn | head -12
echo "--- results.json (usage, scores):"
python3 - "$run/results.json" <<'PY'
import json, sys
d = json.load(open(sys.argv[1]))
def trim(o, depth=0):
    if isinstance(o, dict):
        return {k: trim(v, depth+1) for k, v in o.items() if k not in ("instruction", "prompt", "transcript")}
    if isinstance(o, list):
        return [trim(v, depth+1) for v in o[:6]]
    if isinstance(o, str):
        return o[:80]
    return o
print(json.dumps(trim(d), indent=1)[:2600])
PY
echo "--- grader files:"
ls "$t/verifier" 2>/dev/null
python3 - "$t/verifier/grade.json" <<'PY' 2>&1 | head -20
import json, sys
try:
    g = json.load(open(sys.argv[1]))
except Exception as e:
    print("no grade.json:", e); raise SystemExit
print({k: (v if not isinstance(v, (dict, list, str)) else (f"<{type(v).__name__} len {len(v)}>")) for k, v in g.items()})
PY
