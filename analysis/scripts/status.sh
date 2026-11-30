#!/usr/bin/env bash
echo "now: $(date -Is)"
echo "--- running eval/harbor processes:"
pgrep -af 'eval/run.py|harbor' | cut -c1-110 | head -5 || echo "(none)"
echo "--- containers:"
docker ps --format '{{.Names}}  {{.Status}}' | cut -c1-100 | head -8
echo "--- newest run dir:"
ls -dt "$HOME"/ple/runs/*/ | head -2
echo "--- eval output tail:"
tail -n 6 "$HOME/eval-wind-diaphragm-shear.log" 2>/dev/null | cut -c1-200
