#!/usr/bin/env python3
"""Prints the tail of an agent shell command from trajectory.json that contains a given marker.
Usage: find-command.py <run-name> <marker> [from_char] [n_chars]"""
import glob, json, os, sys

run = os.path.expanduser("~/ple/runs/" + sys.argv[1])
f = glob.glob(run + "/attempt*/jobs/dev/*__*/agent/trajectory.json")[0]
marker = sys.argv[2]
start = int(sys.argv[3]) if len(sys.argv) > 3 else 0
n = int(sys.argv[4]) if len(sys.argv) > 4 else 1500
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
if hits:
    print(hits[0][start:start + n])
