"""Offline flow test of the fixed pre-finish check in the SUBMITTED plan-verify harness (no model, no network).
The fake model writes deliverables at known moments; the real CHECK_SCRIPT runs in a fake container.
Usage (WSL, harness requirements + openpyxl): python test-pv-check-flow.py"""
import asyncio, os, pathlib, subprocess, sys, tempfile

os.environ.update(MODEL_NAME="claude-opus-5-5", OPENAI_API_KEY="test-placeholder", CALL_BUDGET="0", MAX_FIX_ROUNDS="0",
                  PREFINISH_CHECK="1", REGISTER_STEP="0", FREE_MODELS="")
sys.path.insert(0, os.environ.get("PV_DIR") or os.path.expanduser("~/my-harness"))
import serve  # noqa: E402
import openpyxl  # noqa: E402

REPAIR_MARK = "An automatic check opened the"   # shared by the old and the fixed wording


def check(name, cond):
    print(("PASS" if cond else "FAIL"), name)
    if not os.environ.get("PV_DIR"):
        assert cond, name


def good_xlsx(p):
    wb = openpyxl.Workbook(); wb.active.title = "Zones"; wb.active["A1"] = "zone"; wb.save(p)


class Msg:
    def __init__(self, content, tool): self.content, self.tool_calls = content, tool
    def model_dump(self, exclude_none=True):
        d = {"role": "assistant", "content": self.content}
        if self.tool_calls: d["tool_calls"] = self.tool_calls
        return d
class Choice:
    def __init__(self, m): self.message, self.finish_reason = m, "stop"
class Reply:
    def __init__(self, m): self.choices, self.usage = [Choice(m)], None


class Session:
    def __init__(self, root, with_output):
        self.root, self.workdir, self.instruction, self.final_message, self.logs = root, str(root / "filesystem"), "task", "", []
        self.out = root / "filesystem" / "task_folder" / "output"
        if with_output:
            self.out.mkdir(parents=True)
            wb = openpyxl.Workbook(); wb.active.title = "Zones"; wb.save(self.out / "template.xlsx")   # untouched, empty sheet
        else:
            (root / "filesystem").mkdir(parents=True)
    def local(self, s):
        for f in ("/tmp/prefinish_check.py", "/tmp/prefinish_base.json"):
            s = s.replace(f, str(self.root / "ctmp" / os.path.basename(f)))
        return s
    def time_left(self): return None
    async def log(self, m): self.logs.append(m)
    async def usage(self, *a): pass
    async def read_file(self, p): return b""
    async def write_file(self, path, content):
        p = pathlib.Path(self.local(path)); p.parent.mkdir(parents=True, exist_ok=True); p.write_text(content); return len(content)
    async def exec(self, cmd):
        r = subprocess.run(self.local(cmd), shell=True, capture_output=True, text=True)
        return {"exit_code": r.returncode, "output": r.stdout + r.stderr}


def run_case(with_output, first, repair):
    root = pathlib.Path(tempfile.mkdtemp())
    s = Session(root, with_output)
    state = {"worker_wrote": False, "repairs": 0, "repair_wrote": False}
    def write(what):
        if what and with_output:
            t = s.out / "deck_design.xlsx"
            good_xlsx(t) if what == "good" else t.write_text("zone,x0\nA,0\n")
    async def create(**kw):
        msgs = kw["messages"]
        c0 = msgs[0]["content"]   # for Claude the harness wraps it in cache-marked text blocks
        system = c0 if isinstance(c0, str) else " ".join(b.get("text", "") for b in c0 if isinstance(b, dict))
        last = msgs[-1]
        if last.get("role") == "user" and REPAIR_MARK in str(last.get("content")):
            state["repairs"] += 1
            if not state["repair_wrote"]:
                write(repair); state["repair_wrote"] = True
        elif system.startswith("You are an expert engineer") and not state["worker_wrote"]:
            write(first); state["worker_wrote"] = True
        if last.get("role") == "tool" or kw["tool_choice"] == "none":
            return Reply(Msg("done", None))
        return Reply(Msg(None, [{"id": f"c{len(msgs)}", "type": "function", "function": {"name": "bash", "arguments": '{"command": "true"}'}}]))
    serve.client.chat.completions.create = create
    asyncio.run(serve.solve(s))
    return state, s


state, s = run_case(True, "good", None)
if not os.environ.get("PV_DIR"):   # the old harness had no snapshot step; skip only this assertion for it
    check("snapshot taken before the run", (s.root / "ctmp" / "prefinish_base.json").exists())
check("good new file next to an untouched empty-sheet template: CHECK OK, no repair", state["repairs"] == 0 and any("CHECK OK" in l for l in s.logs))
state, s = run_case(True, None, None)
check("worker wrote nothing (template untouched): no false alarm", state["repairs"] == 0)
state, s = run_case(False, None, None)
check("no output/ folder (deliverables elsewhere): no false alarm", state["repairs"] == 0)
state, s = run_case(True, "plain", "good")
check("plain-text .xlsx written by the worker: one repair round", state["repairs"] == 1)
check("check after repair is OK", any("after repair (ok)" in l for l in s.logs))
print("all plan-verify check-flow tests passed")
