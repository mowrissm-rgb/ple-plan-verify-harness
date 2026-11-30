#!/usr/bin/env python3
"""Marks the quota-failed prefinish row (run plan-verify-20261129-113334) INVALID in ablations.csv."""
import csv
p = "/mnt/d/ple-harness/ablations.csv"
rows = list(csv.reader(open(p, newline="")))
n = 0
for r in rows:
    if len(r) > 11 and r[11] == "plan-verify-20261129-113334" and not r[2].startswith("INVALID-"):
        r[2] = "INVALID-" + r[2]; n += 1
csv.writer(open(p, "w", newline="")).writerows(rows)
print("marked", n, "row(s) invalid")