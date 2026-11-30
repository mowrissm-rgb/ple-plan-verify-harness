#!/usr/bin/env python3
"""Prints lines of an agent shell command (from trajectory.json) that match a regex, with line numbers.
Usage: grep-command.py <run-name> <marker-in-command> <regex> [max_lines]"""
import glob, json, os, re, sys

run = os.path.expanduser("~/ple/runs/" + sys.argv[1])
f = glob.glob(run + "/attempt*/jobs/dev/*__*/agent/trajectory.json")[0]
marker, rx = sys.argv[2], re.compile("|".join(re.escape(w) for w in sys.argv[3].split(",")), re.I)  # comma-separated keywords
maxn = int(sys.argv[4]) if len(sys.argv) > 4 else 25
hits = []

def walk(x):
    if isinstance(x, dict):
        for v in x.values():
            walk(v)
    elif isinstance(x, list):
        for v in x:
            walk(v)
    elif isinstance(x, str) and marker in x and len(x) > 300:
        hits.append(x)

walk(json.load(open(f)))
print("hits:", len(hits))
for h in hits[:3]:
    print("--- hit")
    n = 0
    for i, ln in enumerate(h.splitlines()):
        if rx.search(ln):
            print(i, ln[:170])
            n += 1
            if n >= maxn:
                break
