"""Counts tool calls per role (planner / worker / verifier) for finished runs. Prints counts only, no task content."""
import csv
import glob
import os
import re
import sys

LOG = "/mnt/d/ple-harness/results-log.csv"
rows = list(csv.DictReader(open(LOG)))
for r in rows:
    run = os.path.expanduser(f"~/ple/runs/{r['run_dir']}")
    files = glob.glob(f"{run}/attempt*/jobs/dev/*__*/agent/plan-verify.txt")
    if not files:
        print(r["task"], "no log"); continue
    lines = open(files[0], errors="replace").read().splitlines()
    role, counts, tools = "planner", {}, {}
    switches = 0
    for ln in lines:
        if ln.startswith("harness: plan:"):
            role = "worker"
        elif ln.startswith("harness: verifier:"):
            role = "fix-round"
        m = re.match(r"harness: (bash|read_file|write_file) ", ln)
        if m:
            counts[role] = counts.get(role, 0) + 1
            tools[(role, m.group(1))] = tools.get((role, m.group(1)), 0) + 1
    # the harness logs 'plan:' only after the planner ends; calls before it belong to the planner
    print(f"{r['task']}: score={r['score']} calls={r['model_calls']} tool-calls by role={counts}")
    print("   tools:", {f"{a}/{b}": n for (a, b), n in sorted(tools.items())})
