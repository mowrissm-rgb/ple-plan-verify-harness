#!/usr/bin/env bash
# Shows what the two pinned-Gemma runs were doing: line kinds, last lines, timing gaps.
for r in $(ls -dt "$HOME"/ple/runs/*/ | head -12); do
  f=$(ls "$r"/attempt*/jobs/dev/*__*/agent/plan-verify.txt 2>/dev/null | head -1)
  [ -n "$f" ] || continue
  if grep -q -i "gemma" "$f" 2>/dev/null; then
    echo "=========== $(basename $r)  lines=$(wc -l < "$f")"
    echo "--- error/retry kinds:"
    grep -o -i -E "rate limited|busy|daily quota used up|model not available|all models cooling down|Error code: [0-9]+|signature|timed? ?out|reasoning_effort|Invalid|not supported|empty" "$f" | sort | uniq -c | sort -rn | head -8
    echo "--- first 6 non-task lines (cut 220):"
    grep -v -E '^(exec|harness: (bash|read_file|write_file) )' "$f" | head -6 | cut -c1-220 | sed -E 's/(AIza|AQ\.|hf_)[A-Za-z0-9_.-]{8,}/\1<masked>/g'
    echo "--- last 8 lines (cut 260):"
    tail -n 8 "$f" | cut -c1-260 | sed -E 's/(AIza|AQ\.|hf_)[A-Za-z0-9_.-]{8,}/\1<masked>/g'
    ls -l --time-style=+%H:%M:%S "$f" | awk '{print "last write:", $6}'
  fi
done
