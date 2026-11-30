#!/usr/bin/env bash
# Where do deliverables live, and which score is which? For the last N runs.
N="${1:-3}"
for r in $(ls -dt ~/ple/runs/plan-verify-*/ | head -$N | tac); do
  d=$(ls -d $r/attempt*/jobs/dev/*__*/ | head -1)
  echo "===== $(basename $d)"
  echo "reward.txt: $(cat $d/verifier/reward.txt 2>/dev/null | head -c 80)  reward.delivered: $(cat $d/verifier/reward.delivered.txt 2>/dev/null | head -c 80)"
  python3 -c "
import json,sys
d=json.load(open('$r/results.json'))
print('results.json:', [(t['id'], t.get('score')) for t in d['tasks']])"
  echo "artifact dirs:"; (cd $d/artifacts && find . -maxdepth 4 -type d | head -8)
  echo "output files:"; (cd $d/artifacts && find . -path '*output*' -type f | head -8)
done