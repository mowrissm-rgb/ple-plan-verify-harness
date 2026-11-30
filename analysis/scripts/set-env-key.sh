#!/usr/bin/env bash
# Usage: bash set-env-key.sh KEY VALUE   -- sets (or adds) KEY under env: in ~/my-harness/submission.yaml
set -euo pipefail
key="${1:?KEY}"; val="${2:?VALUE}"
f="$HOME/my-harness/submission.yaml"
if grep -qE "^  ${key}:" "$f"; then
  sed -i -E "s#^  ${key}:.*#  ${key}: \"${val}\"#" "$f"
else
  printf '  %s: "%s"\n' "$key" "$val" >> "$f"
fi
sed -n '/^env:/,$p' "$f"
