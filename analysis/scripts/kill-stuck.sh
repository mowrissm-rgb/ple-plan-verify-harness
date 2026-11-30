#!/usr/bin/env bash
# Stops the stuck ablation batch and removes its leftover plebench / harbor task containers.
pkill -f crossmodel.sh; pkill -f ablate.sh; pkill -f 'eval/run.py'; pkill -f 'harbor run'
sleep 3
ids=$(docker ps -aq --filter name=roof-deck-design --filter name=plebench-serve --filter name=plebench-egress --filter name=seismic --filter name=wind-diaphragm)
[ -n "$ids" ] && docker rm -f $ids >/dev/null 2>&1
echo "remaining containers:"; docker ps -a --format '{{.Names}} | {{.Status}}' | head
echo "remaining eval processes:"; pgrep -af 'eval/run.py|crossmodel|ablate' | cut -c1-100 || echo "(none)"
bash /mnt/d/ple-harness/scripts/set-env-key.sh FREE_MODELS "gemini-3.8-flash,gemini-3.7-flash,gemini-3.6-flash,gemini-3.5-flash,gemini-3.1-flash-lite,gemini-3.5-flash-lite" | grep FREE_MODELS | cut -c1-60
