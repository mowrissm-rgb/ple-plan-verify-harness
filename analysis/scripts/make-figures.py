#!/usr/bin/env python3
"""Draft writeup figures from ablations.csv (valid rows only; INVALID-* rows are excluded).
Fig 2: score vs cost (input tokens per run), one point per run, coloured by config group.
Fig 3 (draft): per-run outcome by task (score > 0 or 0), since per-check failure categories are not exported yet.
Usage: python make-figures.py   -> writes D:/ple-harness/figures/*.png"""
import csv, os, collections
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

root = r"D:\ple-harness"
out = os.path.join(root, "figures")
os.makedirs(out, exist_ok=True)
rows = [r for r in csv.DictReader(open(os.path.join(root, "ablations.csv"), encoding="utf-8"))
        if not r["config"].startswith("INVALID-") and r["score"] not in ("", None)
        and r["status"].startswith("ok")]

def group(cfg):
    if cfg.startswith("model-"):
        return cfg
    if cfg.startswith("scale-"):
        return "call-budget scaling"
    if cfg.startswith("budget-hints"):
        return "budget hints"
    if cfg.startswith(("prefinish", "register", "both")):
        return "pre-finish / register steps (gemini-3.1-flash-lite)"
    return "failover pool (baseline etc.)"

fig, ax = plt.subplots(figsize=(7, 4.5))
groups = collections.defaultdict(list)
for r in rows:
    try:
        groups[group(r["config"])].append((float(r["input_tokens"]) / 1e6, float(r["score"])))
    except ValueError:
        pass
for name, pts in sorted(groups.items()):
    ax.scatter([p[0] for p in pts], [p[1] for p in pts], label=f"{name} (n={len(pts)})", s=40, alpha=0.8)
ax.set_xlabel("Input tokens per run (millions)")
ax.set_ylabel("Task score")
ax.set_title("Score vs cost on dev tasks (free-tier Gemini)")
ax.legend(fontsize=7)
ax.grid(alpha=0.3)
fig.tight_layout()
fig.savefig(os.path.join(out, "fig2_score_vs_cost.png"), dpi=150)

# Fig 3: failure breakdown from failure-breakdown.csv (made by scripts/failure-breakdown.py in WSL)
fb = list(csv.DictReader(open(os.path.join(root, "failure-breakdown.csv"), encoding="utf-8")))
order = ["no output within call budget", "file not written", "required fields missing",
         "required sheets empty", "other parse error", "graded invalid, no reason given", "no hard-requirement set passed"]
labels = {"no output within call budget": "No output within call budget",
          "file not written": "Deliverable file not written",
          "required fields missing": "Required fields missing",
          "required sheets empty": "Required sheets empty",
          "other parse error": "Other parse error (e.g. unreadable .docx)",
          "graded invalid, no reason given": "Graded invalid, no reason given",
          "no hard-requirement set passed": "Parsed, but no hard requirement set passed"}
colors = ["#b0b0b0", "#e07b39", "#d9534f", "#c9a227", "#6c8f5a", "#8e6bbf", "#4a7ebb"]
tasks = sorted({r["task"] for r in fb})
fig, ax = plt.subplots(figsize=(9, 4.2))
left = [0] * len(tasks)
for cat, col in zip(order, colors):
    vals = [sum(1 for r in fb if r["task"] == t and r["detail"] == cat) for t in tasks]
    if any(vals):
        ax.barh(tasks, vals, left=left, label=labels[cat], color=col)
        left = [a + b for a, b in zip(left, vals)]
for i, t in enumerate(tasks):
    ax.text(left[i] + 0.1, i, str(left[i]), va="center", fontsize=8)
ax.set_xlabel("Valid dev runs (n = %d); no run passed any hard-requirement set" % len(fb))
ax.set_title("Why runs lost points (%d dev tasks, free-tier Gemini)" % len(tasks))
ax.set_xlim(0, max(left) + 4)
ax.legend(fontsize=7, loc="upper right")
fig.tight_layout()
fig.savefig(os.path.join(out, "fig3_failure_breakdown.png"), dpi=150)
if os.path.exists(os.path.join(out, "fig3_outcomes_draft.png")):
    os.remove(os.path.join(out, "fig3_outcomes_draft.png"))
print("valid rows:", len(rows), "| wrote", os.listdir(out))
