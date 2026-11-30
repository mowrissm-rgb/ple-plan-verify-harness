#!/usr/bin/env bash
# Shows the live trial's harness log: counts of log line kinds and the last 8 lines (trimmed; task text excluded).
set -uo pipefail
run=$(ls -dt "$HOME"/ple/runs/*/ | head -1)
t=$(ls -dt "$run"/attempt*/jobs/dev/*__*/ 2>/dev/null | head -1)
echo "run: $(basename "$run")  started: $(stat -c %y "$run" | cut -c1-19)  now: $(date '+%Y-%m-%d %H:%M:%S')"
f="$t/agent/plan-verify.txt"
echo "lines: $(wc -l < "$f" 2>/dev/null)"
echo "--- counts:"
grep -o -E 'switching model|all models cooling down|daily quota used up|rate limited|busy|model not available|exec \{' "$f" 2>/dev/null | sort | uniq -c
echo "--- last 8 lines (cut to 200 chars; commands/outputs omitted):"
tail -n 8 "$f" 2>/dev/null | grep -v -E '^(exec|harness: (bash|read_file|write_file) )' | cut -c1-200 | sed -E 's/(AIza|AQ\.|hf_)[A-Za-z0-9_.-]{8,}/\1<masked>/g'
