#!/usr/bin/env bash
# For the last N runs: prefinish check lines from plan-verify.txt, plus metrics summary. Usage: prefinish-lines.sh <N>
N="${1:-3}"
for r in $(ls -dt ~/ple/runs/plan-verify-*/ | head -$N | tac); do
  d=$(ls -d $r/attempt*/jobs/dev/*__*/ | head -1)
  echo "===== $(basename $r) $(basename $d)"
  grep -h 'prefinish' $d/agent/plan-verify.txt | cut -c1-700
  python3 - "$d" <<'PY'
import json, glob, sys
d = json.load(open(glob.glob(sys.argv[1] + "/verifier/metrics.json")[0]))
print("  score", d.get("combined_score"), "parse_ok", d.get("parse_ok"), "valid", d.get("valid"), "hard_pass", d.get("hard_pass_rate"),
      "unparseable", [str(x)[:70] for x in d.get("unparseable", [])][:4])
PY
done