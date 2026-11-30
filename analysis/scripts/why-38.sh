#!/usr/bin/env bash
# Prints the most common error/quota lines in each of the last runs' harness logs.
for r in $(ls -dt "$HOME"/ple/runs/*/ | sed -n "${FROM:-3},${TO:-12}p"); do
  s=$(stat -c %y "$r" | cut -c1-16)
  echo "== $(basename $r) $s"
  grep -h -i -E "rate limited|busy|quota|switching|cooling|not available|error|429|503" "$r"/attempt*/jobs/dev/*__*/agent/plan-verify.txt 2>/dev/null | cut -c1-200 | sort | uniq -c | sort -rn | head -4
done
