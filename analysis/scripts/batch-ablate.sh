#!/usr/bin/env bash
# Runs several ablation runs back to back. Usage: bash batch-ablate.sh <tag> <task> [<task> ...]
# Each task is run once; give a task twice to repeat it. Rows go to ablations.csv as <tag>-<n>.
set -uo pipefail
tag="${1:?tag}"; shift
n=0
for task in "$@"; do
  n=$((n+1))
  echo "=== $(date -Is) run $n: $task ($tag-$n)"
  bash /mnt/d/ple-harness/scripts/ablate.sh "$task" "$tag-$n"
done
echo "=== done $(date -Is)"
