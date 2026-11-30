#!/usr/bin/env bash
# Both-steps run: the prefinish / register log lines and the grader's register and parse metrics (no task text).
d=$(ls -dt ~/ple/runs/plan-verify-*/attempt*/jobs/dev/*__*/ | head -1)
echo "run: $(basename $d)  reward.txt=$(cat $d/verifier/reward.txt | head -c 10)"
grep -hE 'harness: (prefinish|register step)' $d/agent/plan-verify.txt | cut -c1-420
python3 - "$d" <<'PY'
import json, glob, sys
d = json.load(open(glob.glob(sys.argv[1] + "/verifier/metrics.json")[0]))
keys = ["parse_ok", "parse_errors", "valid", "hard_pass_rate", "register_recall_hard", "register_recall_all", "register_precision", "register_filed", "register_active"]
print({k: d[k] for k in keys if k in d})
fr, fs = d.get("families_registered"), d.get("families_satisfied")
if isinstance(fr, dict) and isinstance(fs, dict):
    print("H registered", sum(v for k, v in fr.items() if k.startswith("H")), "| H satisfied", sum(v for k, v in fs.items() if k.startswith("H")), "of", sum(1 for k in fr if k.startswith("H")))
PY
grep -cE 'harness: (bash|read_file|write_file) ' $d/agent/plan-verify.txt | sed 's/^/tool calls: /'