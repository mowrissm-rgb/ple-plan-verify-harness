#!/usr/bin/env bash
# Prints the tail of the newest Harbor log, with any key-like strings masked.
set -uo pipefail
run=$(ls -dt "$HOME"/ple/runs/*/ | head -1)
echo "run: $run"
f="$run/attempt1/harbor.log"
tail -n "${1:-60}" "$f" | sed -E 's/(AIza|AQ\.|hf_)[A-Za-z0-9_.-]{8,}/\1<masked>/g'
