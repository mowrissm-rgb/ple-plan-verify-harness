"""Offline test: with the submission's settings (one model, no budget), serve.py calls the model the way the kit's plan-verify sample does."""
import asyncio, os, sys
os.environ.update(MODEL_NAME="claude-opus-5-5", OPENAI_API_KEY="test-placeholder", CALL_BUDGET="0", MAX_FIX_ROUNDS="2",
                  PREFINISH_CHECK=sys.argv[1] if len(sys.argv) > 1 else "1", REGISTER_STEP="0", FREE_MODELS="")
sys.path.insert(0, os.path.expanduser("~/my-harness"))
import serve  # noqa: E402

seen = []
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
    seen.append(kw)
    if kw["messages"][-1]["role"] == "tool" or kw["tool_choice"] == "none":
        return Reply(Msg("PASS", None))
    return Reply(Msg(None, [{"id": f"c{len(seen)}", "type": "function", "function": {"name": "bash", "arguments": '{"command": "true"}'}}]))
serve.client.chat.completions.create = create

class Session:
    instruction, workdir, final_message = "do the task", "/filesystem", ""
    def time_left(self): return None
    async def log(self, m): pass
    async def usage(self, *a): pass
    async def exec(self, c): return {"exit_code": 0, "output": "files checked: 2\nCHECK OK" if "prefinish_check" in c else "ok"}
    async def read_file(self, p): return b""
    async def write_file(self, p, c): return len(c)

def check(name, cond):
    print(("PASS" if cond else "FAIL"), name); assert cond, name

check("single model: FREE_MODE off", serve.FREE_MODE is False)
check("pick_model returns the declared model", serve.pick_model() == "claude-opus-5-5")
asyncio.run(serve.solve(Session()))
check("model_calls were made", len(seen) >= 4)
check("every call uses the declared model", all(k["model"] == "claude-opus-5-5" for k in seen))
check("every call sends reasoning_effort=max", all(k.get("reasoning_effort") == "max" for k in seen))
check("SDK retries match the sample (5)", serve.client.max_retries == 5)
check("no call budget in force", serve.CALL_BUDGET == 0 and serve._reserve == 0)
print("all passed;", len(seen), "fake model calls")