#!/usr/bin/env python3
"""One compact row per run from verifier/metrics.json: parse_ok, mean_p, hard_pass, feasible, cost vs bound, register recall.
Also prints the wind parse error (first 200 chars) if parsing failed. Usage: metrics-table.py <run-name> ..."""
import glob, json, os, sys

def pick(d, *keys):
    for k in keys:
        if k in d:
            return d[k]
    return None

print("run                          task                     parse mean_p  hard  feas  cost/bound   recall_hard  score")
for name in sys.argv[1:]:
    run = os.path.expanduser("~/ple/runs/" + name)
    fs = glob.glob(run + "/attempt*/jobs/dev/*__*/verifier/metrics.json")
    if not fs:
        print(name, "no metrics"); continue
    d = json.load(open(fs[0]))
    task = os.path.basename(os.path.dirname(os.path.dirname(fs[0]))).split("__")[0]
    cost = pick(d, "cost", "installed_cost", "installed_cost_usd")
    bound = pick(d, "cost_bound", "certified_bound_usd", "bound")
    ratio = f"{cost / bound:.2f}" if cost and bound else "-"
    rec = pick(d, "register_recall_hard")
    row = [name[-15:], task[:24], str(d.get("parse_ok")), f"{pick(d, 'mean_p') or 0:.2f}",
           f"{pick(d, 'hard_pass_rate', 'hard_rate') or 0:.2f}",
           str(pick(d, "feasible_all_scenarios", "hard_feasible_all_scenarios")), ratio,
           "-" if rec is None else f"{rec:.2f}", f"{d.get('combined_score') or 0:.3f}"]
    print("  ".join(f"{c:<10}" for c in row))
    if d.get("parse_ok") is False:
        print("   parse error:", str(d.get("parse_errors"))[:200])
