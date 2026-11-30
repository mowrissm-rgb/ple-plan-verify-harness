#!/usr/bin/env bash
# Runs ONE task with the current harness config and logs it to ablations.csv under a config tag.
# Usage: bash ablate.sh <task> <config-tag>
set -uo pipefail
export PATH="$HOME/.local/bin:$PATH"
TASK="${1:?task}"; TAG="${2:?tag}"
LOG=/mnt/d/ple-harness/ablations.csv
[ -f "$LOG" ] || echo "date_utc,task,config,score,status,seconds,model_calls,planner_calls,worker_calls,input_tokens,output_tokens,run_dir,env" > "$LOG"
ENVLINE=$(sed -n '/^env:/,$p' "$HOME/my-harness/submission.yaml" | tail -n +2 | grep -v FREE_MODELS | tr -d ' "' | paste -sd';')
cd "$HOME/ple" || exit 1
# a hung trial must not block a batch: stop the run after 45 minutes (RUN_LIMIT_SEC overrides)
timeout --signal=INT --kill-after=150 "${RUN_LIMIT_SEC:-2700}" \
  uv run python eval/run.py "$HOME/my-harness" --env-file local.env --tasks "$TASK" --trials 1 --attempts 1 > "$HOME/eval-$TASK.log" 2>&1
rc=$?
if [ "$rc" -ge 124 ]; then
  echo "run exceeded the time limit or was killed (exit $rc); cleaning up task containers"
  ids=$(docker ps -aq --filter name="$TASK" --filter name=plebench-serve --filter name=plebench-egress)
  [ -n "$ids" ] && docker rm -f $ids >/dev/null 2>&1
fi
run=$(ls -dt "$HOME"/ple/runs/*/ | head -1)
python3 - "$run" "$TASK" "$TAG" "$LOG" "$ENVLINE" <<'PY'
import csv, glob, json, os, re, sys
run, task, tag, log, env = sys.argv[1:6]
try:
    d = json.load(open(os.path.join(run, "results.json")))
    t = next(x for x in d["tasks"] if x["id"] == task)
except Exception as e:
    d, t = {}, {"score": "", "status": f"no-result ({e})", "seconds": "", "tokens": {}}
text = "".join(open(f, errors="replace").read() for f in glob.glob(os.path.join(run, "attempt*/jobs/dev/*__*/agent/plan-verify.txt")))
calls = re.findall(r"done after (\d+) request", text)
role, planner, worker = "planner", 0, 0
for ln in text.splitlines():
    if ln.startswith("harness: plan:"): role = "worker"
    if re.match(r"harness: (bash|read_file|write_file) ", ln):
        if role == "planner": planner += 1
        else: worker += 1
tok = t.get("tokens") or {}
row = [d.get("date", ""), task, tag, t.get("score", ""), t.get("status", ""), t.get("seconds", ""),
       calls[-1] if calls else "", planner, worker, tok.get("input", ""), tok.get("output", ""),
       run.rstrip("/").split("/")[-1], env]
csv.writer(open(log, "a", newline="")).writerow(row)
print("logged:", dict(zip(["date","task","config","score","status","seconds","calls","planner_tool_calls","worker_tool_calls","in","out"], row[:11])))
PY
