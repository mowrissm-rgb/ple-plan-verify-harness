#!/usr/bin/env bash
# Lists file names (no contents) in a run dir, to locate grader output. Usage: list-run-files.sh <run-name>
r="$HOME/ple/runs/${1:?run name}"
find "$r" -maxdepth 6 -type f -not -path '*/artifacts/*' | sed "s#$r/##" | head -60
echo "--- results.json top-level keys:"
python3 -c "import json,sys; d=json.load(open('$r/results.json')); print(list(d.keys())); print([ (k, list(v.keys()) if isinstance(v,dict) else type(v).__name__) for k,v in d['tasks'][0].items()][:20])"
