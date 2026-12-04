#!/usr/bin/env python3
"""Pre-finish deliverable check, run inside the task container (no model call).

Usage:
  python3 prefinish_check.py <workdir> --snapshot <file>   record the deliverable files present before the agent starts
  python3 prefinish_check.py <workdir> [--baseline <file>] check the files created or changed since the snapshot

Deliverable places (tasks differ): <workdir>/output, <workdir>/*/output, <workdir>/*/submission, /app/output and
/app/files/*/submission. Only files the agent created or changed are checked, so untouched templates never count. A
missing folder or an unchanged folder is NOT a problem (the task may keep deliverables elsewhere). Problems are
files that are empty, unreadable, invalid JSON, not a real PDF, plain text with an Office extension, Office documents
without text, or workbooks with an empty named sheet. Placeholder text is only a warning. Prints "PROBLEMS:" lines
or "CHECK OK".
"""
import glob, io, json, os, re, sys, zipfile


def roots(workdir):
    pats = [os.path.join(workdir, "output"), os.path.join(workdir, "*", "output"), os.path.join(workdir, "*", "submission"),
            "/app/output", "/app/files/*/submission"]
    seen = []
    for p in pats:
        for d in sorted(glob.glob(p)):
            if os.path.isdir(d) and d not in seen:
                seen.append(d)
    return seen


def listing(workdir):
    out = {}
    for root in roots(workdir):
        for d, _, fs in os.walk(root):
            for f in fs:
                p = os.path.join(d, f)
                try:
                    st = os.stat(p)
                except OSError:
                    continue
                out[p] = (st.st_size, int(st.st_mtime_ns))
    return out


def kind(data):
    head = data[:200]
    if head.strip()[:1] in (b"{", b"[", b"#", b"<") or all(c < 128 for c in head):
        return "plain text"
    return "binary data"


def check_file(name, data, problems, warnings):
    low = name.lower()
    if os.path.basename(low).startswith("."):
        return  # .keep and similar markers are meant to be empty
    if len(data) == 0:
        problems.append(name + " is empty (0 bytes)")
        return
    if low.endswith((".docx", ".xlsx", ".pptx")):
        if not zipfile.is_zipfile(io.BytesIO(data)):
            problems.append(name + " is not a valid Office file; it is " + kind(data) + " with an Office extension, so it cannot be opened")
            return
        try:
            if low.endswith(".docx"):
                import xml.etree.ElementTree as ET
                body = zipfile.ZipFile(io.BytesIO(data)).read("word/document.xml")
                text = "".join(ET.fromstring(body).itertext()).strip()
                if not text:
                    problems.append(name + " opens but has no text")
                hits = re.findall(r"TODO|TBD|PLACEHOLDER|lorem ipsum", text, re.I)
                if hits:
                    warnings.append(name + " contains placeholder text (" + str(len(hits)) + " times)")
            elif low.endswith(".xlsx"):
                import openpyxl
                wb = openpyxl.load_workbook(io.BytesIO(data))
                for ws in wb.worksheets:
                    if ws.title in ("Sheet", "Sheet1"):
                        continue  # the blank default sheet a library leaves behind
                    if not any(c.value is not None for r in ws.iter_rows() for c in r):
                        problems.append(name + ": sheet '" + ws.title + "' is empty")
        except ImportError:
            pass
        except Exception as e:
            problems.append(name + " cannot be opened: " + type(e).__name__ + " " + str(e)[:80])
    elif low.endswith(".json"):
        try:
            json.loads(data.decode("utf-8-sig"))
        except Exception as e:
            problems.append(name + " is not valid JSON: " + str(e)[:80])
    elif low.endswith((".csv", ".txt", ".md")):
        if not data.strip():
            problems.append(name + " has no content")
        hits = re.findall(rb"TODO|TBD|PLACEHOLDER|lorem ipsum", data, re.I)
        if hits:
            warnings.append(name + " contains placeholder text (" + str(len(hits)) + " times)")
    elif low.endswith(".pdf"):
        if not data.startswith(b"%PDF"):
            problems.append(name + " is not a PDF file")


def main(argv):
    workdir = argv[1]
    if "--snapshot" in argv:
        path = argv[argv.index("--snapshot") + 1]
        with open(path, "w") as f:
            json.dump({p: list(v) for p, v in listing(workdir).items()}, f)
        print("snapshot: " + str(len(listing(workdir))) + " files")
        return
    base = {}
    if "--baseline" in argv:
        try:
            base = {p: tuple(v) for p, v in json.load(open(argv[argv.index("--baseline") + 1])).items()}
        except (OSError, ValueError):
            base = {}
    now = listing(workdir)
    changed = sorted(p for p, v in now.items() if base.get(p) != v)
    problems, warnings, n = [], [], 0
    for p in changed:
        try:
            data = open(p, "rb").read()
        except OSError as e:
            problems.append(p + " cannot be read: " + str(e)[:80])
            continue
        if p.lower().endswith(".zip"):
            try:
                z = zipfile.ZipFile(io.BytesIO(data))
                bad = z.testzip()
                if bad:
                    problems.append(p + " is damaged at " + bad)
                for m in z.namelist():
                    if not m.endswith("/"):
                        check_file(m, z.read(m), problems, warnings)
                        n += 1
            except Exception as e:
                problems.append(p + " cannot be opened as a zip: " + str(e)[:100])
        else:
            check_file(os.path.relpath(p, workdir) if p.startswith(workdir) else p, data, problems, warnings)
            n += 1
    print("files checked: " + str(n) + " (new or changed in " + str(len(roots(workdir))) + " deliverable folders)")
    if problems:
        print("PROBLEMS:")
        for p in problems[:12]:
            print("- " + p)
    for w in warnings[:5]:
        print("warning: " + w)
    if not problems:
        print("CHECK OK")


if __name__ == "__main__":
    main(sys.argv)
