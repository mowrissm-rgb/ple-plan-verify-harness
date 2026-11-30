#!/usr/bin/env bash
# Records the three finished runs (planner uncapped) as the baseline rows of ablations.csv.
set -euo pipefail
LOG=/mnt/d/ple-harness/ablations.csv
[ -f "$LOG" ] || echo "date_utc,task,config,score,status,seconds,model_calls,planner_calls,worker_calls,input_tokens,output_tokens,run_dir,env" > "$LOG"
grep -q 'baseline' "$LOG" && { echo "baseline already seeded"; exit 0; }
cat >> "$LOG" <<'EOF'
2026-11-28T04:00:01Z,wind-diaphragm-shear,baseline,0.0,ok,379,58,23,35,742625,7716,plan-verify-20261128-035215,CALL_BUDGET=60;MAX_FIX_ROUNDS=1;PLANNER_CALLS=0
2026-11-28T04:11:39Z,seismic-diaphragm-shear,baseline,0.058824,ok,292,59,23,36,1166550,6791,,CALL_BUDGET=60;MAX_FIX_ROUNDS=1;PLANNER_CALLS=0
2026-11-28T04:18:52Z,roof-deck-design,baseline,0.109524,ok,341,58,24,34,1404133,26422,,CALL_BUDGET=60;MAX_FIX_ROUNDS=1;PLANNER_CALLS=0
EOF
cat "$LOG" | cut -d, -f2-9
