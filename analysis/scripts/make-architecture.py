#!/usr/bin/env python3
"""Draws Figure 1 (architecture) to D:/ple-harness/figures/fig1_architecture.png. Run with Python 3.14 (has matplotlib)."""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

out = r"D:\ple-harness\figures"
os.makedirs(out, exist_ok=True)

INK, MUTED, LINE = "#1f2933", "#52606d", "#9aa5b1"
BLUE, GREEN, AMBER, GREY, RED = "#dbe8f7", "#dcefdc", "#fbecc8", "#eceff3", "#f6d9d6"
EDGE = {BLUE: "#3b6ea8", GREEN: "#4d8a4d", AMBER: "#b88a1c", GREY: "#7b8794", RED: "#b04a40"}

fig, ax = plt.subplots(figsize=(11, 6.4))
ax.set_xlim(0, 110)
ax.set_ylim(0, 64)
ax.axis("off")


def box(x, y, w, h, title, sub=None, fc=BLUE, fs=9.5):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.25,rounding_size=1.2",
                                fc=fc, ec=EDGE[fc], lw=1.3))
    if sub:
        ax.text(x + w / 2, y + h * 0.70, title, ha="center", va="center", fontsize=fs, color=INK, weight="bold")
        ax.text(x + w / 2, y + h * 0.30, sub, ha="center", va="center", fontsize=7.6, color=MUTED, linespacing=1.3)
    else:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center", fontsize=fs, color=INK, weight="bold")


def group(x, y, w, h, label):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.3,rounding_size=1.5",
                                fc="none", ec=LINE, lw=1.0, ls=(0, (4, 3))))
    ax.text(x + 1.2, y + h - 1.4, label, fontsize=8.3, color=MUTED, weight="bold", va="top")


def arrow(p, q, label=None, rad=0.0, lx=0.0, ly=0.0, color=INK, ls="-", both=False):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="<|-|>" if both else "-|>", mutation_scale=11, lw=1.3,
                                 color=color, connectionstyle=f"arc3,rad={rad}", linestyle=ls))
    if label:
        ax.text((p[0] + q[0]) / 2 + lx, (p[1] + q[1]) / 2 + ly, label, fontsize=7.4, color=MUTED,
                ha="center", va="center", bbox=dict(fc="white", ec="none", pad=0.6))


# ---- left: sandbox -------------------------------------------------------
group(1, 8, 27, 49, "Task sandbox (Harbor container)")
ax.text(14.5, 52.2, "no direct internet: egress sidecar", fontsize=7.4, color=MUTED, ha="center", style="italic")
box(3, 38, 23, 12, "Task files", "task.md, project/, library/,\ntemplates/ (inputs)", GREY)
box(3, 24, 23, 10, "Tools", "bash, read_file, write_file\n(Python: openpyxl, ezdxf, ...)", GREY)
box(3, 10, 23, 9, "output/submission.zip", "the only thing graded", AMBER, fs=9)
arrow((14.5, 24), (14.5, 19), "writes", lx=4.2)

# ---- middle: harness -----------------------------------------------------
group(37, 8, 41, 49, "Our harness (serve.py, plan-verify base)")
ax.text(57.5, 52.2, "all roles share one call budget", fontsize=7.4, color=MUTED, ha="center", style="italic")
box(40, 39, 16, 11, "Planner", "reads the task,\nwrites a plan", BLUE)
box(59, 39, 16, 11, "Worker", "executes the plan\nwith tools", BLUE)
box(59, 24, 16, 10, "Verifier", "checks the outputs,\nlists gaps", BLUE)
box(40, 24, 16, 10, "Fix round", "worker repairs gaps,\nverifier re-checks (max 1)", BLUE, fs=9.5)
box(40, 10, 35, 9, "Budget and wrap-up",
    "60 model calls per task, 45-min run limit;\nnear the limit the agent is told to write its files", AMBER, fs=9)
arrow((56, 44.5), (59, 44.5))
arrow((67, 39), (67, 34))
arrow((59, 30.5), (56, 30.5))
arrow((56, 27.5), (59, 27.5))
# tool calls: Worker -> Tools, passing under the Planner and above the fix round
arrow((61, 39), (26, 33.5), "tool calls", ly=1.6)
# task files -> planner
arrow((26, 44.5), (40, 44.5), "reads", ly=1.8)

# ---- right: model access -------------------------------------------------
group(87, 8, 22, 49, "Model access")
box(89, 28, 18, 21, "Failover pool",
    "FREE_MODELS list; switch\non 429 / 503 / 404.\nCooldowns: per-day 6 h,\nper-minute 65 s, busy 30 s", GREEN)
box(89, 10, 18, 11, "Model API", "local: Gemini free tier\nentry: google-cloud/<id>", GREY, fs=9)
arrow((98, 28), (98, 21), None)
arrow((75, 44.5), (89, 44.5), "model calls", ly=1.8)
arrow((75, 29), (89, 36), None, rad=0.0)
ax.text(82.5, 30.2, "model calls", fontsize=7.4, color=MUTED, ha="center", rotation=22)

# ---- bottom: grading -----------------------------------------------------
box(3, 0.4, 75, 5, "Grader (not ours): parses the zip, re-analyses the design in every scenario, scores 0 to 1",
    None, RED, fs=8.6)
arrow((14.5, 10), (14.5, 5.9))

ax.text(55, 62.6, "Figure 1. Architecture: a plan-verify harness with free-quota failover and a call budget",
        ha="center", fontsize=10.5, color=INK, weight="bold")
fig.tight_layout()
fig.savefig(os.path.join(out, "fig1_architecture.png"), dpi=160, facecolor="white")
print("wrote fig1_architecture.png")
