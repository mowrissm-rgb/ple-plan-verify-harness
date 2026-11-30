#!/usr/bin/env bash
# Prints a compact view of one run's agent log. Usage: read-trajectory.sh <run-name> [what] [from] [to]
# what = task | plan | actions | tail | final | zones   (actions use only the 'harness:' lines, cut to 150 chars)
r="$HOME/ple/runs/${1:?run name}"
t=$(ls -d "$r"/attempt*/jobs/dev/*__*/ | head -1)
f="$t/agent/plan-verify.txt"
case "${2:-actions}" in
  task)    head -c 7000 "$r"/tasks/*/environment/filesystem/*/task.md ;;
  plan)    sed -n '/harness: plan:/,/harness: /p' "$f" | head -60 | cut -c1-400 ;;
  actions) grep -n -E '^harness: (bash|read_file|write_file)' "$f" | sed -n "${3:-1},${4:-200}p" | cut -c1-150 ;;
  tail)    tail -n 30 "$f" | cut -c1-300 ;;
  final)   head -60 "$t/deliverables/final_message.md" | cut -c1-500 ;;
  zones)   grep -o -i -E "zone[s]?[^\"]{0,80}" "$f" | sort | uniq -c | sort -rn | head -25 ;;
esac
