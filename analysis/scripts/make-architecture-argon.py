#!/usr/bin/env python3
"""Figure (architecture) for the Argon entry: agy (kit sample) + MCP bridge + pre-finish check, on Gemini 4 Argon.
Writes D:/ple-harness/argon-safety/fig1_architecture.png. Run with Python 3.14 (has matplotlib)."""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

out = r"D:\ple-harness\argon-safety"
os.makedirs(out, exist_ok=True)
INK, MUTED, LINE = "#1f2933", "#52606d", "#9aa5b1"
BLUE, GREEN, AMBER, GREY, RED = "#dbe8f7", "#dcefdc", "#fbecc8", "#eceff3", "#f6d9d6"
EDGE = {BLUE: "#3b6ea8", GREEN: "#4d8a4d", AMBER: "#b88a1c", GREY: "#7b8794", RED: "#b04a40"}

fig, ax = plt.subplots(figsize=(11, 6.4))
ax.set_xlim(0, 110); ax.set_ylim(0, 64); ax.axis("off")


def box(x, y, w, h, title, sub=None, fc=BLUE, fs=9.5):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.25,rounding_size=1.2", fc=fc, ec=EDGE[fc], lw=1.3))
    if sub:
        ax.text(x + w / 2, y + h * 0.70, title, ha="center", va="center", fontsize=fs, color=INK, weight="bold")
        ax.text(x + w / 2, y + h * 0.30, sub, ha="center", va="center", fontsize=7.6, color=MUTED, linespacing=1.3)
    else:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center", fontsize=fs, color=INK, weight="bold")


def group(x, y, w, h, label):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.3,rounding_size=1.5", fc="none", ec=LINE, lw=1.0, ls=(0, (4, 3))))
    ax.text(x + 1.2, y + h - 1.4, label, fontsize=8.3, color=MUTED, weight="bold", va="top")


def arrow(p, q, label=None, lx=0.0, ly=0.0, ls="-", color=INK):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=11, lw=1.3, color=color, linestyle=ls))
    if label:
        ax.text((p[0] + q[0]) / 2 + lx, (p[1] + q[1]) / 2 + ly, label, fontsize=7.4, color=MUTED, ha="center", va="center",
                bbox=dict(fc="white", ec="none", pad=0.6))


# task container
group(1, 8, 27, 49, "Task container (Harbor)")
ax.text(14.5, 52.2, "no direct internet: egress sidecar", fontsize=7.4, color=MUTED, ha="center", style="italic")
box(3, 38, 23, 11, "Task files", "instruction, project/,\nlibrary/, templates/", GREY)
box(3, 24, 23, 10, "Deliverable folders", "output/, submission/,\n/app/output (task-specific)", AMBER, fs=9)
box(3, 10, 23, 9, "Grader (not ours)", "re-analyses the files,\nscores 0 to 1", RED, fs=9)
arrow((14.5, 24), (14.5, 19), "graded", lx=4.5)

# serve container / harness
group(33, 8, 50, 49, "Serve container: serve.py (kit agy-gemini sample + our check)")
box(35, 42, 21, 8, "1. Snapshot", "record deliverable files\n(prefinish_check.py)", GREEN, fs=9)
box(60, 42, 21, 8, "2. agy run", "Antigravity CLI, headless,\neffort high", BLUE, fs=9)
box(35, 29, 21, 9, "MCP bridge", "task_mcp.py: shell, read,\nwrite, edit file", BLUE, fs=9)
box(60, 29, 21, 9, "3. Pre-finish check", "new or changed files only;\nno model call", GREEN, fs=9)
box(35, 13, 46, 10, "4. One repair run (same conversation)",
    "only if a file is empty, unreadable, a plain-text Office file,\nan Office file without text or a workbook with an empty sheet", AMBER, fs=9)
arrow((56, 46), (60, 46))
arrow((61, 42.5), (54, 38))
ax.text(60.5, 39.0, "tool calls", fontsize=7.4, color=MUTED, ha="left", va="center")
arrow((35, 30.5), (28, 30.5))
ax.text(44.5, 26.2, "acts on the container (shell, files)", fontsize=7.0, color=MUTED, ha="center", va="center")
arrow((72, 42), (72, 38), "then", lx=3.2)
arrow((70.5, 29), (70.5, 23), "problems found", lx=7)
ax.text(70.5, 52.5, "resumes on stall / rate limit (up to 4 runs)", fontsize=7.4, color=MUTED, ha="center", style="italic")

# model
group(87, 8, 22, 49, "Model access")
box(89, 34, 18, 14, "Gemini 4 Argon", "google-cloud/gemini-4-argon\nvia the Gemini API\n(built into agy)", GREY, fs=9)
box(89, 12, 18, 12, "Public reference", "agy + Argon on the hidden\nset: 0.406 (organizers,\nple-bench.com)", GREY, fs=8.6)
arrow((81, 46), (89, 43), "model calls", ly=2.2)

ax.text(55, 62.6, "Figure 2. Architecture: the kit's agy harness on Gemini 4 Argon, with a deterministic pre-finish repair",
        ha="center", fontsize=10.5, color=INK, weight="bold")
fig.tight_layout()
fig.savefig(os.path.join(out, "fig1_architecture.png"), dpi=160, facecolor="white")
print("wrote fig1_architecture.png")
