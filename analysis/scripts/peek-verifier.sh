#!/usr/bin/env bash
# Prints sizes and the first lines of each verifier file of a run (trimmed). Usage: peek-verifier.sh <run-name> [lines]
r="$HOME/ple/runs/${1:?run name}"
n="${2:-12}"
v=$(ls -d "$r"/attempt*/jobs/dev/*__*/verifier | head -1)
wc -c "$v"/* | sed "s#$v/##"
for f in paper_score.log test-stdout.txt metrics.json; do
  echo "=== $f (first $n lines, cut 220)"
  head -n "$n" "$v/$f" 2>/dev/null | cut -c1-220
done
