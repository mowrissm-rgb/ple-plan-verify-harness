#!/usr/bin/env bash
# Tail of verifier.log (first 220 chars per line) for given run suffixes.
for r in "$@"; do
  d=$(ls -d ~/ple/runs/plan-verify-20261129-$r/attempt*/jobs/dev/*__*/ | head -1)
  echo "== $r"
  tail -8 $d/verifier/verifier.log | cut -c1-220
  echo "-- test-stdout"
  tail -4 $d/verifier/test-stdout.txt | cut -c1-220
done