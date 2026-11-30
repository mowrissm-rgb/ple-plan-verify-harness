#!/usr/bin/env python3
"""Prints top-level scalar metrics (and counts for dict/list fields) of verifier/metrics.json per run.
Usage: show-metrics.py <run-name> [<run-name> ...]   (no task text is printed)"""
import glob, json, os, sys

for name in sys.argv[1:]:
    run = os.path.expanduser("~/ple/runs/" + name)
    fs = glob.glob(run + "/attempt*/jobs/dev/*__*/verifier/metrics.json")
    if not fs:
        print("=====", name, "no metrics.json"); continue
    d = json.load(open(fs[0]))
    task = os.path.basename(os.path.dirname(os.path.dirname(fs[0]))).split("__")[0]
    print("=====", name, task)
    for k, v in d.items():
        if isinstance(v, (int, float, bool)) or (isinstance(v, str) and len(v) < 60):
            print(f"  {k} = {v}")
        elif isinstance(v, dict):
            vals = list(v.values())
            if vals and all(isinstance(x, (int, float)) for x in vals):
                print(f"  {k}: {len(vals)} entries, sum={sum(vals):g}, zeros={sum(1 for x in vals if x == 0)}")
            else:
                print(f"  {k}: dict[{len(v)}]")
        elif isinstance(v, list):
            print(f"  {k}: list[{len(v)}]")
