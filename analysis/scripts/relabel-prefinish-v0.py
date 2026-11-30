#!/usr/bin/env python3
"""Relabels the first prefinish run (path bug in the check) in ablations.csv so it is not mistaken for the fixed check."""
import csv
p = "/mnt/d/ple-harness/ablations.csv"
rows = list(csv.reader(open(p, newline="")))
n = 0
for r in rows:
    if len(r) > 2 and r[2] == "prefinish-gemini-3.1-flash-lite":
        r[2] = "prefinish-v0-pathbug-gemini-3.1-flash-lite"; n += 1
csv.writer(open(p, "w", newline="")).writerows(rows)
print("relabelled", n, "rows")