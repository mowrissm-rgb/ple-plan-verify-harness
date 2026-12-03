#!/usr/bin/env python3
"""Offline test of the pre-finish check: extracts CHECK_SCRIPT from serve.py and runs it on sample output folders."""
import ast, io, json, os, subprocess, sys, tempfile, zipfile

src = open("/mnt/d/ple-harness/my-harness/serve.py").read()
ast.parse(src)  # serve.py still parses
script = next(ast.literal_eval(n.value) for n in ast.parse(src).body
              if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "CHECK_SCRIPT")
sp = tempfile.mktemp(suffix=".py"); open(sp, "w").write(script)

def run(files, as_zip, nested=False):
    root = tempfile.mkdtemp(); out = os.path.join(root, "task_folder", "output") if nested else os.path.join(root, "output"); os.makedirs(out)
    if as_zip:
        with zipfile.ZipFile(os.path.join(out, "submission.zip"), "w") as z:
            for k, v in files.items(): z.writestr(k, v)
    else:
        for k, v in files.items():
            p = os.path.join(out, k); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "wb").write(v)
    return subprocess.run([sys.executable, sp, root], capture_output=True, text=True).stdout

def office(kind):  # a real zip container, no content
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z: z.writestr("[Content_Types].xml", "<Types/>")
    return b.getvalue()

cases = {
  "no output dir (deliverables elsewhere): no false alarm": (None, False, "CHECK OK"),
  "empty output folder: no false alarm": ({}, False, "CHECK OK"),
  "good json+csv": ({"a.json": b'{"x":1}', "b.csv": b"a,b\n1,2\n"}, True, "CHECK OK"),
  "bad json": ({"a.json": b"{oops"}, True, "not valid JSON"),
  "zero byte file": ({"a.csv": b""}, False, "is empty"),
  "docx as plain text": ({"specs/26 20 00.docx": b"SECTION 26 20 00 LOW-VOLTAGE ..."}, True, "not a valid Office file"),
  "pdf not pdf": ({"r.pdf": b"hello"}, False, "not a PDF"),
  "placeholder warning": ({"n.md": b"# Notes\nTBD here\n"}, True, "warning"),
}
bad = 0
for nm, f, z, exp in [("nested good zip", {"a.json": b"{}"}, True, "CHECK OK"), ("nested bad docx in zip", {"s.docx": b"text"}, True, "not a valid Office file"), ("nested loose empty file", {"a.csv": b""}, False, "is empty")]:
    o = run(f, z, nested=True); ok = exp in o; bad += not ok
    print(("PASS" if ok else "FAIL"), nm, "->", o.strip().splitlines()[-1][:100])
for name, (files, as_zip, expect) in cases.items():
    if files is None:
        root = tempfile.mkdtemp(); out = subprocess.run([sys.executable, sp, root], capture_output=True, text=True).stdout
    else:
        out = run(files, as_zip)
    ok = expect in out
    bad += not ok
    print(("PASS" if ok else "FAIL"), name, "->", out.strip().splitlines()[-1][:110] if out.strip() else "(no output)")
try:
    import docx, openpyxl
    d = docx.Document(); d.add_paragraph("hello"); b = io.BytesIO(); d.save(b)
    print("real docx:", "CHECK OK" in run({"a.docx": b.getvalue()}, True))
    d2 = docx.Document(); b2 = io.BytesIO(); d2.save(b2)
    print("empty docx flagged:", "has no text" in run({"a.docx": b2.getvalue()}, True))
    wb = openpyxl.Workbook(); wb.active.title = "Data"; b3 = io.BytesIO(); wb.save(b3)
    print("empty xlsx flagged:", "is empty" in run({"a.xlsx": b3.getvalue()}, True))
except ImportError as e:
    print("python-docx/openpyxl not installed here, Office content checks skipped:", e)
print("FAILED" if bad else "all basic cases passed")