#!/usr/bin/env bash
# Tails the newest trial's harness logs (keys masked, long lines cut).
set -uo pipefail
run=$(ls -dt "$HOME"/ple/runs/*/ | head -1)
t=$(ls -dt "$run"/attempt*/jobs/dev/*__*/ | head -1)
echo "trial: $t"
for f in serve.log plan-verify.txt egress.log; do
  echo "=== $f ($(wc -l < "$t/agent/$f" 2>/dev/null || echo 0) lines)"
  tail -n "${1:-15}" "$t/agent/$f" 2>/dev/null | cut -c1-400
done | sed -E 's/(AIza|AQ\.|hf_)[A-Za-z0-9_.-]{8,}/\1<masked>/g'
