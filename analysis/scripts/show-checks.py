#!/usr/bin/env python3
"""Summarize per-check results of a run from verifier/paper_score.json. Usage: show-checks.py <run-name> [--structure]
Prints key structure, or one line per check (id/name, weight, pass/score), names trimmed to 70 chars."""
import glob, json, os, sys

run = os.path.expanduser("~/ple/runs/" + sys.argv[1])
f = glob.glob(run + "/attempt*/jobs/dev/*__*/verifier/paper_score.json")[0]
d = json.load(open(f))

def shape(x, depth=0):
    if isinstance(x, dict):
        return {k: shape(v, depth + 1) for k, v in list(x.items())[:12]} if depth < 3 else "dict"
    if isinstance(x, list):
        return [shape(x[0], depth + 1), f"...{len(x)} items"] if x else []
    return type(x).__name__

if "--structure" in sys.argv:
    print(json.dumps(shape(d), indent=1)[:2500])
    sys.exit()

items = d.get("checks") or d.get("results") or d.get("items") or []
for c in items:
    name = str(c.get("name") or c.get("id") or c.get("check") or "?")[:70]
    print(name, "|", c.get("weight", ""), "|", c.get("passed", c.get("score", c.get("ok", ""))))
print("total keys:", list(d.keys())[:15])
