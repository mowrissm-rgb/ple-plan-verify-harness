#!/usr/bin/env python3
"""Per roof-deck run: how many hard (H*) and soft (S*) requirement families were satisfied / registered."""
import glob, json, os

runs = {"041149": "baseline", "042151": "planner-cap-8", "045412": "baseline-repeat", "053549": "budget-hints-1",
        "062036": "scale-120", "063116": "scale-240", "105840": "gemini-3.1-flash-lite"}
print("run     config                  H sat/21  H reg  S sat/7  recall_hard  reward")
for r, cfg in runs.items():
    base = os.path.expanduser("~/ple/runs/plan-verify-20261128-" + r)
    d = json.load(open(glob.glob(base + "/attempt*/jobs/dev/*__*/verifier/metrics.json")[0]))
    sat, reg = d["families_satisfied"], d["families_registered"]
    hs = sum(v for k, v in sat.items() if k.startswith("H"))
    hr = sum(v for k, v in reg.items() if k.startswith("H"))
    ss = sum(v for k, v in sat.items() if k.startswith("S"))
    rew = open(glob.glob(base + "/attempt*/jobs/dev/*__*/verifier/reward.txt")[0]).read().strip()
    print(f"{r}  {cfg:<22}  {hs:>6}   {hr:>5}  {ss:>6}   {d.get('register_recall_hard', 0):.2f}        {rew}")
