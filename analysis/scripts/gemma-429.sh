#!/usr/bin/env bash
# Prints the full text of the first Gemma 429 and counts which quota metric/limit it names.
f=$(ls "$HOME"/ple/runs/plan-verify-20261128-120630/attempt*/jobs/dev/*__*/agent/plan-verify.txt | head -1)
grep -m1 "rate limited" "$f" | cut -c1-1200
echo "--- quota fields:"
grep -o -E "quotaMetric[^,]*|quotaId[^,]*|quotaValue[^,]*|retryDelay[^,]*" "$f" | sort | uniq -c | sort -rn | head -10
echo "--- input tokens per call so far (done lines):"
grep -o -E "done after [0-9]+ request[^\n]*" "$f" | head -3
