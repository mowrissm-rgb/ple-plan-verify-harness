#!/usr/bin/env python3
"""Classifies each valid dev run by why it lost points, from verifier/metrics.json. Writes D:/ple-harness/failure-breakdown.csv.
Categories:
  no_deliverable      - grader could not parse the output (file missing, fields missing, empty sheets) or no metrics at all
  parsed_hard_fail    - output parsed, but no hard-requirement set passed (every run so far); score is partial credit only
Detail columns keep only generic grader messages (not task text). Run with WSL python3."""
import csv, glob, json, os, re

# every valid run in ablations.csv (status ok, not INVALID-), so the figure follows the data
RUNS = [r["run_dir"] for r in csv.DictReader(open("/mnt/d/ple-harness/ablations.csv", encoding="utf-8"))
        if not r["config"].startswith("INVALID-") and r["status"].startswith("ok") and r["score"] not in ("", None)]
base = os.path.expanduser("~/ple/runs/")
out = "/mnt/d/ple-harness/failure-breakdown.csv"

def kind_of(errs):
    t = " ".join(map(str, errs)).lower()
    if "missing" in t and ".xlsx" in t: return "file not written"
    if "no '" in t or "is missing or not an object" in t: return "required fields missing"
    if "empty" in t: return "required sheets empty"
    return "other parse error"

rows = []
for r in RUNS:
    fs = glob.glob(base + r + "/attempt*/jobs/dev/*__*/verifier/metrics.json")
    ds = glob.glob(base + r + "/attempt*/jobs/dev/*__*")
    if not ds:
        print("skipped (no trial folder):", r); continue
    task = os.path.basename(ds[0]).split("__")[0]
    r = r.replace("plan-verify-", "")
    if not fs:
        rows.append([r, task, "no_deliverable", "no output within call budget", "", "", 0.0]); continue
    d = json.load(open(fs[0]))
    cost = d.get("cost") or d.get("installed_cost") or d.get("installed_cost_usd")
    bound = d.get("cost_bound") or d.get("certified_bound_usd") or d.get("bound")
    ratio = round(cost / bound, 2) if cost and bound and bound > 0 and cost != float("inf") else ""
    # some graders have no parse_ok field; they report valid = 1 for a gradable deliverable
    if d.get("parse_ok") is None and "valid" in d:
        gradable = d["valid"] in (1, 1.0)
        if not gradable:
            rows.append([r, task, "no_deliverable", "graded invalid, no reason given", "", "", d.get("combined_score", 0.0)]); continue
    elif d.get("parse_ok") is not True:
        gradable = False
    else:
        gradable = True
    if not gradable:
        detail = kind_of(d["parse_errors"]) if d.get("parse_errors") else "no output within call budget"
        rows.append([r, task, "no_deliverable", detail, "", "", 0.0])
    else:
        rows.append([r, task, "parsed_hard_fail", "no hard-requirement set passed", d.get("mean_p", ""), ratio,
                     d.get("combined_score", "")])
with open(out, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["run", "task", "category", "detail", "mean_p", "cost_over_bound", "combined_score"])
    w.writerows(rows)
cats = {}
for x in rows:
    cats[(x[1], x[2])] = cats.get((x[1], x[2]), 0) + 1
for k, v in sorted(cats.items()):
    print(k, v)
print("by detail:", {k: sum(1 for x in rows if x[3] == k) for k in sorted({x[3] for x in rows})})
