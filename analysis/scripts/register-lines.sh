#!/usr/bin/env bash
# For the last N runs: register-step log lines and register-related metrics (no task text).
N="${1:-3}"
for r in $(ls -dt ~/ple/runs/plan-verify-*/ | head -$N | tac); do
  d=$(ls -d $r/attempt*/jobs/dev/*__*/ | head -1)
  echo "===== $(basename $d)  reward.txt=$(cat $d/verifier/reward.txt | head -c 10)"
  grep -h 'register step' $d/agent/plan-verify.txt | cut -c1-120
  grep -hE 'harness: (bash|write_file|read_file) ' $d/agent/plan-verify.txt | wc -l | sed 's/^/  tool calls total: /'
  python3 - "$d" <<'PY'
import json, glob, sys
d = json.load(open(glob.glob(sys.argv[1] + "/verifier/metrics.json")[0]))
keys = ["parse_ok", "valid", "hard_pass_rate", "register_recall_hard", "register_recall_all", "register_precision", "register_found", "register_active", "register_filed", "register_wrong"]
print("  ", {k: d[k] for k in keys if k in d})
fr = d.get("families_registered")
if isinstance(fr, dict):
    print("   H families registered:", sum(v for k, v in fr.items() if k.startswith("H")), "of", sum(1 for k in fr if k.startswith("H")))
mh = d.get("register_missing_hard")
if isinstance(mh, list): print("   register_missing_hard:", len(mh))
print("   unparseable:", [str(x)[:60] for x in d.get("unparseable", [])][:3])
PY
done