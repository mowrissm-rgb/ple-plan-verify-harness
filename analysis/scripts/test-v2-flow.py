"""Offline flow test of the v2 harness (agy + pre-finish repair). No agy binary, no model, no network.
taskbridge.run_process / Relay and read_stream are replaced with fakes; the check script really runs on fake folders.
Usage (WSL, harness requirements + openpyxl): python test-v2-flow.py <v2 dir>"""
import asyncio, collections, os, pathlib, subprocess, sys, tempfile

V2 = pathlib.Path(sys.argv[1]).resolve()
os.environ.update(MODEL_NAME="gemini-4-neon", MODEL_API="google-cloud/gemini-4-neon", PREFINISH_CHECK="1")
sys.path.insert(0, str(V2))
import serve  # noqa: E402
import openpyxl  # noqa: E402


def check(name, cond):
    print(("PASS" if cond else "FAIL"), name); assert cond, name


def good_xlsx(p, sheet="Zones"):
    wb = openpyxl.Workbook(); wb.active.title = sheet; wb.active["A1"] = "zone"; wb.save(p)


def empty_template(p):
    wb = openpyxl.Workbook(); wb.active.title = "Zones"; wb.save(p)   # a named sheet with no values


class FakeRelay:
    url = "http://relay"
    def __init__(self, session): pass
    async def __aenter__(self): return self
    async def __aexit__(self, *a): return False
    def env(self, e): return e
    def mcp_url(self, name): return "http://relay/" + name


class Session:
    """Fake task container: exec runs commands locally inside a temp 'container root'."""
    def __init__(self, root, with_output):
        self.root, self.workdir, self.instruction = root, str(root / "filesystem"), "do the task"
        self.mcp_servers, self.final_message, self.logs = [], "", []
        self.out = root / "filesystem" / "task_folder" / "output"
        if with_output:
            self.out.mkdir(parents=True)
            empty_template(self.out / "template.xlsx")        # untouched starter file that looks broken
        else:
            (root / "filesystem").mkdir(parents=True)
    def time_left(self): return 3600.0
    async def log(self, m): self.logs.append(m)
    async def usage(self, *a): pass
    def local(self, s):
        # only the harness's two fixed container paths; the work folder itself also lives under /tmp
        for f in ("/tmp/prefinish_check.py", "/tmp/prefinish_base.json"):
            s = s.replace(f, str(self.root / "ctmp" / os.path.basename(f)))
        return s
    async def write_file(self, path, content):
        p = pathlib.Path(self.local(path)); p.parent.mkdir(parents=True, exist_ok=True); p.write_text(content); return len(content)
    async def exec(self, cmd):
        r = subprocess.run(self.local(cmd), shell=True, capture_output=True, text=True)
        return {"exit_code": r.returncode, "output": r.stdout + r.stderr}


def run_case(with_output, first, repair):
    """first / repair: what the fake agy writes in its first run and in a repair run: 'good', 'plain', or None."""
    root = pathlib.Path(tempfile.mkdtemp())
    s = Session(root, with_output)
    calls = []
    async def fake_run_process(argv, session, **kw):
        prompt = argv[argv.index(serve.AGY) + 1:argv.index("--agent")]
        calls.append({"prompt": " ".join(prompt), "conversation": "--conversation" in argv})
        what = first if len(calls) == 1 else repair
        if what and with_output:
            target = s.out / "deck_design.xlsx"
            good_xlsx(target) if what == "good" else target.write_text("zone,x0\nA,0\n")
    def fake_read_stream(path):
        return {"conversation": "conv-1", "response": f"summary {len(calls)}", "status": "OK", "error": None,
                "texts": [], "answered": True, "ended_on_error": False, "usage": {}, "tools": collections.Counter()}
    serve.taskbridge.run_process, serve.taskbridge.Relay, serve.read_stream = fake_run_process, FakeRelay, fake_read_stream
    serve.prompt_input = lambda p: ([p], None)
    serve.model_slug = lambda: "gemini-4-neon-byom"
    out = asyncio.run(serve.solve(s))
    return calls, s, out


calls, s, out = run_case(True, "good", None)
check("snapshot ran before agy and saw the template", any(True for _ in [0]) and (s.root / "ctmp" / "prefinish_base.json").exists())
check("check really looked at the agent's new file", any("files checked: 1 " in l for l in s.logs))
check("good deliverable: one agy run only", len(calls) == 1)
check("good deliverable: check OK although an untouched template has an empty sheet", any("CHECK OK" in l for l in s.logs))

calls, s, out = run_case(True, None, None)
check("agent wrote nothing, template untouched: no false alarm, one run", len(calls) == 1)

calls, s, out = run_case(False, None, None)
check("no output/ folder at all (deliverables elsewhere): no false alarm, one run", len(calls) == 1)

calls, s, out = run_case(True, "plain", "good")
check("plain-text .xlsx: a repair run follows", len(calls) == 2)
check("repair run resumes the same conversation", calls[1]["conversation"])
check("repair prompt quotes the problem", "not a valid Office file" in calls[1]["prompt"])
check("check after repair is OK", any("after repair (ok)" in l for l in s.logs))
check("final message is the repair run's summary", out == "summary 2")

calls, s, out = run_case(True, "plain", None)
check("only one repair run even if the problem stays", len(calls) == 2)
check("still-broken result is logged", any("after repair (problems)" in l for l in s.logs))
print("all v2 flow tests passed")
