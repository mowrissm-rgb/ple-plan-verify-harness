#!/usr/bin/env python3
"""Headline numbers over all valid runs (ablations.csv status ok, not INVALID-): count, tasks, max hard_pass_rate, categories, score range."""
import csv, glob, json, os, statistics
rows = [r for r in csv.DictReader(open("/mnt/d/ple-harness/ablations.csv", encoding="utf-8"))
        if not r["config"].startswith("INVALID-") and r["status"].startswith("ok") and r["score"] not in ("", None)]
hp, scores = [], []
for r in rows:
    fs = glob.glob(os.path.expanduser("~/ple/runs/" + r["run_dir"] + "/attempt*/jobs/dev/*__*/verifier/metrics.json"))
    if fs:
        d = json.load(open(fs[0])); hp.append(d.get("hard_pass_rate"))
    scores.append(float(r["score"]))
fb = list(csv.DictReader(open("/mnt/d/ple-harness/failure-breakdown.csv", encoding="utf-8")))
nd = sum(1 for x in fb if x["category"] == "no_deliverable")
print("valid runs:", len(rows), "| classified:", len(fb), "| tasks:", len({x["task"] for x in fb}))
print("hard_pass_rate values seen:", sorted({h for h in hp if h is not None}), "| runs with a value:", sum(h is not None for h in hp))
print("no gradable deliverable:", nd, "of", len(fb), "| parsed but failed hard reqs:", len(fb) - nd)
print("score min/median/max: %.3f / %.3f / %.3f; zeros: %d" % (min(scores), statistics.median(scores), max(scores), sum(s == 0 for s in scores)))
print("by task (n, mean score):")
for t in sorted({r["task"] for r in rows}):
    v = [float(r["score"]) for r in rows if r["task"] == t]; print("  %-32s n=%2d mean=%.3f max=%.3f" % (t, len(v), sum(v)/len(v), max(v)))