#!/usr/bin/env python3
"""Fills the two blank run_dir cells in ablations.csv (early baselines), matched by finish time to the run folders in ~/ple/runs."""
import csv, os
p = "/mnt/d/ple-harness/ablations.csv"
rows = list(csv.reader(open(p, newline="")))
h = rows[0]; i_run, i_task, i_cfg, i_date = h.index("run_dir"), h.index("task"), h.index("config"), h.index("date_utc")
fix = {("roof-deck-design", "2026-11-28T04:18:52Z"): "plan-verify-20261128-041149",
       ("seismic-diaphragm-shear", "2026-11-28T04:11:39Z"): "plan-verify-20261128-040524"}
n = 0
for r in rows[1:]:
    k = (r[i_task], r[i_date])
    if k in fix and not r[i_run]:
        assert os.path.isdir(os.path.expanduser("~/ple/runs/" + fix[k])), fix[k]
        r[i_run] = fix[k]; n += 1
csv.writer(open(p, "w", newline="")).writerows(rows)
print("filled", n)