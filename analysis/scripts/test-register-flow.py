"""Offline flow test of REGISTER_STEP in serve.solve(): fake model that always wants another tool call, fake session. No model calls."""
import asyncio, os, sys
os.environ.update(MODEL_NAME="gemini-3.5-flash", FREE_MODELS="a", OPENAI_API_KEY="test-placeholder",
                  CALL_BUDGET="20", REGISTER_STEP=sys.argv[1], REGISTER_RESERVE="6", MAX_FIX_ROUNDS="0", PREFINISH_CHECK=(sys.argv[2] if len(sys.argv) > 2 else "0"))
sys.path.insert(0, os.path.expanduser("~/my-harness"))
import serve  # noqa: E402

log, stage = [], {"n": 0}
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
async def create(**kw):
    stage["n"] += 1
    msgs = kw["messages"]
    saw_register = any(isinstance(m.get("content"), str) and m["content"].startswith("Before you finish, one more step") for m in msgs)
    log.append(("register" if saw_register else "main", kw["tool_choice"]))
    if kw["tool_choice"] == "none":
        return Reply(Msg("summary text", None))
    return Reply(Msg(None, [{"id": f"c{stage['n']}", "type": "function", "function": {"name": "bash", "arguments": '{"command": "true"}'}}]))
serve.client.chat.completions.create = create

class Session:
    instruction, workdir, final_message = "do the task", "/filesystem", ""
    def time_left(self): return None
    async def log(self, m): print("   log:", m[:100])
    async def usage(self, *a): pass
    checks = 0
    async def exec(self, c):
        if "--snapshot" in c:
            return {"exit_code": 0, "output": "snapshot: 0 files"}
        if "prefinish_check" in c:
            Session.checks += 1
            # first check reports a problem (forces the repair round), later ones are clean
            return {"exit_code": 0, "output": "PROBLEMS:\n- a.xlsx is not a valid Office file" if Session.checks == 1 else "CHECK OK"}
        return {"exit_code": 0, "output": "ok"}
    async def read_file(self, p): return b""
    async def write_file(self, p, c): return len(c)
asyncio.run(serve.solve(Session()))
main = sum(1 for k, _ in log if k == "main"); reg = sum(1 for k, _ in log if k == "register")
print(f"checks run: {Session.checks}")
print(f"REGISTER_STEP={sys.argv[1]}: total calls {len(log)}, before register prompt {main}, after {reg}")
if len(sys.argv) > 2 and sys.argv[2] == "1" and sys.argv[1] == "1":
    assert Session.checks == 3, f"expected check, check after repair, check after register step; got {Session.checks}"
    assert reg > 0 and len(log) <= 20 + 4
elif sys.argv[1] == "1":
    assert reg > 0, "register step did not run"
    assert main <= 20 - 6 + 2, "planner+worker did not stop at budget minus reserve (plus wrap-up calls)"
    assert len(log) <= 20 + 3, "total calls far over the budget"
else:
    assert reg == 0 and len(log) <= 20 + 3
print("PASS")