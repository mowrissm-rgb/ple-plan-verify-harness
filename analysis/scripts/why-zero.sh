#!/usr/bin/env bash
# For each run: verifier files, whether a submission zip exists, and the short text fields / error lists of metrics.json (no task text).
for r in "$@"; do
  d=$(ls -d ~/ple/runs/plan-verify-20261129-$r/attempt*/jobs/dev/*__*/ | head -1)
  echo "===== $r $(basename $d)"
  ls $d/verifier | head; find $d -name 'submission.zip' -printf '%p %s bytes\n' | head -2
  python3 - "$d" <<'PY'
import json, sys, glob
d = json.load(open(glob.glob(sys.argv[1] + "/verifier/metrics.json")[0]))
for k, v in d.items():
    if isinstance(v, str) and len(v) >= 60: print(" ", k, "=", v[:200].replace("\n", " "))
    elif isinstance(v, list) and v and k in ("unparseable", "package_errors", "errors"): print(" ", k, [str(x)[:90] for x in v[:4]])
    elif isinstance(v, dict) and k not in ("per_item", "sim_detail") and len(v) < 6: print(" ", k, str(v)[:200])
PY
  grep -hE 'gave up|QuotaExhausted|budget' $d/agent/plan-verify.txt | cut -c1-160 | sort | uniq -c | sort -rn | head -3
done