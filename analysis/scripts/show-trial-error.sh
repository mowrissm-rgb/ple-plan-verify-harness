#!/usr/bin/env bash
# Shows the exception recorded for the newest run's trials (masked), plus the end of any exception/serve logs.
set -uo pipefail
run=$(ls -dt "$HOME"/ple/runs/*/ | head -1)
for t in "$run"/attempt*/jobs/dev/*__*/; do
  echo "=== $t"
  ls "$t"
  [ -f "$t/exception.txt" ] && { echo "--- exception.txt (tail)"; tail -n 40 "$t/exception.txt"; }
  python3 - "$t/result.json" <<'PY'
import json, sys
try:
    d = json.load(open(sys.argv[1]))
    e = d.get("exception_info")
    print("--- exception_info:", json.dumps(e, indent=1)[:2500] if e else None)
except Exception as ex:
    print("no result.json:", ex)
PY
  [ -d "$t/agent" ] && { echo "--- agent dir:"; ls "$t/agent"; }
done 2>&1 | sed -E 's/(AIza|AQ\.|hf_)[A-Za-z0-9_.-]{8,}/\1<masked>/g'
