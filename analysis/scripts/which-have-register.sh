#!/usr/bin/env bash
# Which tasks' metrics.json have register fields (names only, no task text)
for r in 20261130-081913 20261130-080900 20261130-080447 20261129-094250 20261129-100547; do
  f=$(ls ~/ple/runs/plan-verify-$r/attempt*/jobs/dev/*__*/verifier/metrics.json | head -1)
  echo "$(basename $(dirname $(dirname $f)) | cut -d_ -f1): $(python3 -c "import json,sys;d=json.load(open('$f'));print([k for k in d if 'regist' in k], d.get('register_recall_hard'), d.get('register_found'))")"
done