"""Offline test of the free-model failover helpers in serve.py (makes no model calls)."""
import os
import sys

os.environ["MODEL_NAME"] = "gemini-3.5-flash"
os.environ["FREE_MODELS"] = "a,b,c"
os.environ["OPENAI_API_KEY"] = "test-placeholder"  # the client needs one to be created
sys.path.insert(0, os.path.expanduser("~/my-harness"))
import serve  # noqa: E402


class Err(Exception):
  def __init__(self, status, text):
    super().__init__(text)
    self.status_code = status


def check(name, cond):
  print(("PASS" if cond else "FAIL"), name)
  assert cond, name


check("starts with first model", serve.pick_model() == "a")
check("503 -> busy", serve.cool_down("a", Err(503, "high demand")) == "busy")
check("falls over to b", serve.pick_model() == "b")
why = serve.cool_down("b", Err(429, "Generate content requests per day limit exceeded"))
check("per-day 429 detected", why == "daily quota used up")
check("falls over to c", serve.pick_model() == "c")
check("per-minute 429", serve.cool_down("c", Err(429, "rate limit per minute")) == "rate limited")
check("all cooling -> None", serve.pick_model() is None)
wait, all_daily = serve.cooldown_left()
check("wait is positive and not all daily", wait > 0 and not all_daily)
serve._cooling["a"] = (serve._cooling["a"][0], True)
serve._cooling["c"] = (serve._cooling["c"][0], True)
check("all daily detected", serve.cooldown_left()[1])
check("404 marks unavailable", serve.cool_down("a", Err(404, "no such model")) == "model not available" and "a" in serve._unavailable)
check("400 is not a cooldown", serve.cool_down("b", Err(400, "bad request")) is None)

msgs = [
    {"role": "assistant", "tool_calls": [{"id": "1", "extra_content": {"google": {"thought_signature": "abc"}}}]},
    {"role": "tool", "content": "x"},
]
serve.bypass_signatures(msgs)
check("signature replaced", msgs[0]["tool_calls"][0]["extra_content"]["google"]["thought_signature"] == serve.SIGNATURE_BYPASS)
print("all tests passed")
