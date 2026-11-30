#!/usr/bin/env bash
# Runs the next N untried dev tasks from queue.txt on the free-quota harness, one after another,
# and appends one row per task to results-log.csv. Stops early when the free quota is gone.
# Usage (inside Ubuntu WSL):  bash /mnt/d/ple-harness/scripts/daily-run.sh [max_tasks=2]
set -uo pipefail
export PATH="$HOME/.local/bin:$PATH"
MAX="${1:-2}"
ROOT=/mnt/d/ple-harness
QUEUE="$ROOT/queue.txt"
LOG="$ROOT/results-log.csv"
[ -f "$LOG" ] || echo "date_utc,task,score,status,seconds,model_calls,input_tokens,cached_tokens,output_tokens,failover_switches,quota_exhausted,run_dir" > "$LOG"

# tasks already measured (status ok) in the log
done_tasks=$(awk -F, 'NR>1 && $4=="ok" {print $2}' "$LOG" | sort -u)
mapfile -t todo < <(grep -v -E '^\s*(#|$)' "$QUEUE" | while read -r t; do grep -qx "$t" <<<"$done_tasks" || echo "$t"; done)
echo "tasks left in queue: ${#todo[@]}; running up to $MAX"

n=0
for task in "${todo[@]}"; do
  [ "$n" -ge "$MAX" ] && break
  echo "=== $(date -Is) starting $task"
  cd "$HOME/ple" || exit 1
  uv run python eval/run.py "$HOME/my-harness" --env-file local.env --tasks "$task" --trials 1 --attempts 1 > "$HOME/eval-$task.log" 2>&1
  run=$(ls -dt "$HOME"/ple/runs/*/ | head -1)
  python3 - "$run" "$task" "$LOG" <<'PY'
import csv, glob, json, os, re, sys
run, task, log = sys.argv[1], sys.argv[2], sys.argv[3]
try:
    d = json.load(open(os.path.join(run, "results.json")))
    t = next(x for x in d["tasks"] if x["id"] == task)
except Exception as e:
    t = {"score": "", "status": f"no-result ({e})", "seconds": "", "tokens": {}}
text = ""
for f in glob.glob(os.path.join(run, "attempt*/jobs/dev/*__*/agent/plan-verify.txt")):
    text += open(f, errors="replace").read()
calls = 0
m = re.findall(r"done after (\d+) request", text)
if m:
    calls = int(m[-1])
switches = len(re.findall(r"switching model", text))
exhausted = "used up its daily quota" in text and "every free model" in text
tok = t.get("tokens") or {}
row = [d.get("date", "") if isinstance(d, dict) else "", task, t.get("score", ""), t.get("status", ""),
       t.get("seconds", ""), calls, tok.get("input", ""), tok.get("cache", ""), tok.get("output", ""),
       switches, int(exhausted), run.rstrip("/").split("/")[-1]]
with open(log, "a", newline="") as fh:
    csv.writer(fh).writerow(row)
print("logged:", dict(zip(["date","task","score","status","seconds","calls","in","cache","out","switches","exhausted"], row)))
sys.exit(3 if exhausted else 0)
PY
  rc=$?
  n=$((n+1))
  if [ "$rc" = 3 ]; then echo "free quota exhausted for today; stopping."; break; fi
done
echo "=== batch finished $(date -Is). Log: $LOG"
