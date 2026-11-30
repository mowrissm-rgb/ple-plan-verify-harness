#!/usr/bin/env bash
run=$(ls -dt "$HOME"/ple/runs/*/ | head -1)
t=$(ls -dt "$run"/attempt*/jobs/dev/*__*/ 2>/dev/null | head -1)
echo "== containers"; docker ps --format '{{.Names}} | {{.Status}} | {{.Image}}' | cut -c1-150
echo "== trial dir"; ls "$t" "$t/agent" 2>&1 | head -20
echo "== trial.log (tail)"; tail -n 8 "$t/trial.log" 2>/dev/null | cut -c1-250
echo "== harbor.log (tail)"; tail -n 8 "$run/attempt1/harbor.log" 2>/dev/null | cut -c1-250
echo "== memory / load"; free -m | head -2; uptime
