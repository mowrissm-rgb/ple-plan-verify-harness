#!/usr/bin/env python3
"""Runs the pre-finish check on the real submission zips of past runs (copied into a temp layout; task contents are not printed)."""
import ast, glob, os, shutil, subprocess, sys, tempfile
src = open("/mnt/d/ple-harness/my-harness/serve.py").read()
script = next(ast.literal_eval(n.value) for n in ast.parse(src).body
              if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "CHECK_SCRIPT")
sp = tempfile.mktemp(suffix=".py"); open(sp, "w").write(script)
for run in sys.argv[1:]:
    z = glob.glob(os.path.expanduser(f"~/ple/runs/plan-verify-{run}/attempt*/jobs/dev/*__*/artifacts/filesystem/*/output/submission.zip"))
    if not z: print(run, "no zip"); continue
    root = tempfile.mkdtemp(); os.makedirs(root + "/t/output"); shutil.copy(z[0], root + "/t/output/submission.zip")
    out = subprocess.run([sys.executable, sp, root], capture_output=True, text=True).stdout.strip().splitlines()
    print(run, "|", " / ".join(l[:95] for l in out[:6]))