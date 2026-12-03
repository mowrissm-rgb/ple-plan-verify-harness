# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Plan-work-verify harness running three specialized agent roles per task.

1. The planner inspects the task's files and writes a plan describing each
   deliverable, its path and format, and how to verify it.
2. The worker executes the task using the plan; its answer becomes the final
   message.
3. The verifier starts with a fresh conversation containing only the task, the
   plan, and the worker's summary. It inspects the deliverables and replies
   `PASS` or lists specific gaps, which are sent back to the worker for up to
   `MAX_FIX_ROUNDS` rounds while sufficient time remains.

The planner and verifier receive only `bash` and `read_file` and are instructed
not to modify any files.
"""

import asyncio
import json
import os
import re
import shlex
import time

import openai
import taskbridge

MODEL = os.environ["MODEL_NAME"]
# The model's highest reasoning level: max for Claude, GLM, GPT-6 and
# DeepSeek-V4, high for the others (Gemini refuses max). REASONING_EFFORT
# overrides it.
MAX_EFFORT_MODELS = ("claude", "glm", "gpt-6", "deepseek-v4")
EFFORT = os.environ.get("REASONING_EFFORT") or (
    "max" if any(m in MODEL.lower() for m in MAX_EFFORT_MODELS) else "high"
)
# a fix round wraps up this long before the time limit, and a wrap-up call may
# take as long
WRAP_UP_SEC = 240
WRAP_UP = {
    "role": "user",
    "content": "Time is up for this step. Stop and reply with your answer.",
}
RESULT_CHARS = 20_000  # a longer tool result loses its middle
# Seconds between retries once the SDK's own quick retries are exhausted.
RETRY_WAITS = (5, 15, 30, 60, 120)
# How endpoints word a 400 saying the conversation no longer fits the context
# window: Claude, OpenAI and vLLM, Gemini, xAI.
CONTEXT_FULL = re.compile(
    r"context.?(length|window)|prompt is too long|maximum prompt length"
    r"|exceed[^.]{0,40}(token|context)",
    re.I,
)
CUT_KEEP = 1000  # characters a tool result keeps once the context is full
# times in a row an empty or cut-off reply gets a "continue" before the run
# stops
MAX_NUDGES = 3
# lower it for a small context window
MAX_OUTPUT_TOKENS = int(os.environ.get("MAX_OUTPUT_TOKENS", "32000"))
# Claude caches a prompt prefix only when marked with cache_control. Each call
# marks the system prompt and the latest message (using 2 of Claude's 4 cache
# breakpoints) so each turn reads the prior conversation from cache. Other
# providers cache automatically without markers.
CACHE_MARK = "claude" in MODEL.lower()
# the planner wraps up once it has used this share of the task's time
PLAN_SHARE = 0.1
# the worker wraps up when this share is left, to keep time for checking and
# fixing
CHECK_SHARE = 0.25
# a check or a fix round starts only with this long to work before its own
# wrap-up
MIN_STEP_SEC = 120
MAX_FIX_ROUNDS = int(os.environ.get("MAX_FIX_ROUNDS", "2"))
# PREFINISH_CHECK=1: after the worker finishes, a script (no model call) opens
# the deliverable files the agent created or changed (output/, submission/ and
# /app/output folders, snapshotted at the start) and the worker gets one more
# round if one is empty or unreadable. A missing or unchanged folder is never a
# problem. It needs at least PREFINISH_MIN_CALLS calls left.
PREFINISH_CHECK = os.environ.get("PREFINISH_CHECK", "0") == "1"
PREFINISH_MIN_CALLS = 4
PREFINISH_REPAIR_CALLS = 6
# REGISTER_STEP=1: the planner and worker stop REGISTER_RESERVE calls before
# CALL_BUDGET, and a last worker round rebuilds the task's requirements
# register from the project documents with those calls (total calls unchanged).
REGISTER_STEP = os.environ.get("REGISTER_STEP", "0") == "1"
REGISTER_RESERVE = int(os.environ.get("REGISTER_RESERVE", "15"))
REGISTER_PROMPT = (
    "Before you finish, one more step. The task is scored on how many of the"
    " applicable requirements your deliverables record. If the task asks for"
    " a requirements, constraints, compliance or assumptions register (or any"
    " list of the requirements you applied), do this now: (1) with ONE Python"
    " script, extract the text of every project document and list every"
    " clause or requirement that constrains the work, with its source; (2)"
    " compare that list with your register; (3) rewrite the register so it has"
    " one entry per distinct requirement, citing the source and how the design"
    " meets it, and keep the other deliverables consistent with it; (4) if the"
    " task needs output/submission.zip, rebuild it, then open the files again"
    " to check them. If the task asks for no such register, reply 'no"
    " register' and change nothing. Finish with a short updated summary."
)
# A plain string literal on purpose: the offline tests read it with ast.
CHECK_SCRIPT = r'''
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
'''

# --- Free-quota mode -------------------------------------------------------
# FREE_MODELS: comma-separated models, strongest first. When one hits a quota
# or capacity error the harness moves to the next instead of waiting, and it
# comes back once that model's cooldown ends. Empty: only MODEL is used.
FREE_MODELS = [
    m.strip() for m in os.environ.get("FREE_MODELS", "").split(",") if m.strip()
] or [MODEL]
# With one model there is nothing to fail over to: the harness then behaves as
# the kit's plan-verify sample (SDK retries, recover() backoff, no cooldowns).
FREE_MODE = len(FREE_MODELS) > 1
# CALL_BUDGET: model calls one run may use before every step wraps up (0 = no
# limit). Lets a run fit inside a daily free quota, and gives a compute axis
# for score-vs-budget plots.
CALL_BUDGET = int(os.environ.get("CALL_BUDGET", "0"))
# PLANNER_CALLS: model calls the read-only planner may use before it must hand
# over its plan (0 = no cap). The rest of the budget goes to the worker.
PLANNER_CALLS = int(os.environ.get("PLANNER_CALLS", "0"))
# BUDGET_HINTS=1: tell the roles how many model calls they have, batch their
# work into few calls, and append the calls left to every tool result.
BUDGET_HINTS = os.environ.get("BUDGET_HINTS", "0") == "1"
DAY_COOLDOWN = 6 * 3600  # a per-day quota error: skip the model for 6 hours
MINUTE_COOLDOWN = 65  # a per-minute quota error
BUSY_COOLDOWN = 30  # "high demand" and other 5xx errors
# Gemini checks thought signatures on tool calls; a signature from another model
# is rejected. Google documents this value for calls whose signature is unknown.
SIGNATURE_BYPASS = "skip_thought_signature_validator"

# The evaluator sets OPENAI_BASE_URL and OPENAI_API_KEY for every model.
# The SDK handles quick retries; recover() handles longer backoffs. Because
# calls are non-streaming, a max-effort response can take over 15 minutes
# before any bytes arrive, so the timeout matches the egress proxy's 30-minute
# idle limit.
client = openai.AsyncOpenAI(
    max_retries=int(os.environ.get("SDK_RETRIES", "5")), timeout=1800
)

_cooling = {}  # model -> (monotonic time it is usable again, daily quota hit)
_unavailable = set()  # models the endpoint does not know (404)
_calls = 0  # successful model calls so far, over all steps and tasks
_reserve = 0  # calls kept back from the planner and worker for REGISTER_STEP


class QuotaExhausted(RuntimeError):
  """Every model in `FREE_MODELS` has used up its per-day quota."""


def pick_model():
  """Returns the first model in `FREE_MODELS` that is not cooling down.

  Returns:
    A model name, or `None` when every usable model is cooling down.
  """
  if not FREE_MODE:
    return MODEL
  now = time.monotonic()
  for model in FREE_MODELS:
    if model not in _unavailable and _cooling.get(model, (0, False))[0] <= now:
      return model
  return None


def cooldown_left():
  """Seconds until the first cooling model is usable, and whether all are daily.

  Returns:
    A `(seconds, all_daily)` pair; `all_daily` is `True` when every usable model
    has hit its per-day quota.
  """
  now = time.monotonic()
  usable = [m for m in FREE_MODELS if m not in _unavailable]
  states = [_cooling.get(m, (0, False)) for m in usable]
  if not states:
    return 0.0, False
  return (
      max(0.0, min(until for until, _ in states) - now),
      all(daily and until > now for until, daily in states),
  )


def cool_down(model, exc):
  """Records why `model` failed and when to try it again.

  Args:
    model: The model whose call failed.
    exc: The `openai.APIError` the call raised.

  Returns:
    A short reason when the failure is a quota, capacity or unknown-model error
    that another model may avoid, otherwise `None`.
  """
  status = getattr(exc, "status_code", None)
  now = time.monotonic()
  if status == 404:
    _unavailable.add(model)
    return "model not available"
  if status == 429:
    daily = re.search(r"per.?day", str(exc), re.I) is not None
    wait = DAY_COOLDOWN if daily else MINUTE_COOLDOWN
    _cooling[model] = (now + wait, daily)
    return "daily quota used up" if daily else "rate limited"
  if status in (500, 502, 503, 504):
    _cooling[model] = (now + BUSY_COOLDOWN, False)
    return "busy"
  return None


def bypass_signatures(messages):
  """Replaces Gemini thought signatures in the history with the bypass value.

  Args:
    messages: The conversation, modified in place.
  """
  for m in messages:
    for call in m.get("tool_calls") or []:
      google = (call.get("extra_content") or {}).get("google")
      if isinstance(google, dict) and "thought_signature" in google:
        google["thought_signature"] = SIGNATURE_BYPASS

PLANNER = """You plan an engineering task that another engineer will carry out in a Linux container with no internet \
access. Inspect the task's files with your tools (bash starts in {workdir}), but do not create or change any file. \
Then reply with the plan: each deliverable with its exact path and format, what it must contain, the data and method \
to use, and how to check it."""

WORKER = """You are an expert engineer working on a task in a Linux container with no internet access. Your tools \
act inside it, and bash starts in {workdir}. A plan for the task follows it; use it, and correct it where the files \
show it is wrong. Compute with code, not by hand. Write each deliverable exactly where and in the format the task \
asks, then open it again to check it. When you are done, reply without calling a tool: a short summary of each \
deliverable, where it is, and the key results."""

VERIFIER = """You check an engineer's work on a task in a Linux container. You get the task, the plan, and the \
engineer's summary of what was delivered. Open every deliverable with your tools (bash starts in {workdir}) and check \
it against the task: the path, the format, every part the task asks for, and the key numbers, recomputed. Do not \
create or change any file. If everything holds, reply with the single word PASS and nothing else. Otherwise reply \
with a numbered list of the gaps, each specific enough to fix."""

if BUDGET_HINTS and CALL_BUDGET:
  PLANNER += (
      f"\n\nYou have very few model calls: about {CALL_BUDGET} for the whole"
      " task, shared with the engineer who builds the deliverables. Do not"
      " explore step by step. Each bash command should inspect many files at"
      " once (a recursive listing, the head of several files, one Python script"
      " that prints the text of every PDF and the cells of every table). Stop"
      " exploring as soon as you can specify the deliverables."
  )
  WORKER += (
      f"\n\nYour model calls are limited: about {CALL_BUDGET} for the whole"
      " task, and every tool result ends with the calls left. Do not explore"
      " one file at a time. Use one bash command to inspect everything you"
      " still need, then write one complete Python script per deliverable that"
      " computes and writes the whole file with every sheet, row and section"
      " the task asks for, and run it and print a check of the result in the"
      " same command. Keep your last 3 calls for checking and fixing."
  )


def tool(name, description, **params):
  """Builds an OpenAI function-tool definition dictionary.

  Args:
    name: Tool function name.
    description: Human-readable tool description.
    **params: Parameter names mapped to their JSON Schema type strings.

  Returns:
    An OpenAI function-tool specification dictionary.
  """
  return {
      "type": "function",
      "function": {
          "name": name,
          "description": description,
          "parameters": {
              "type": "object",
              "properties": {k: {"type": v} for k, v in params.items()},
              "required": list(params),
          },
      },
  }


TOOLS = [
    tool(
        "bash",
        "Run a bash command (120 s limit) and return its exit code and output.",
        command="string",
    ),
    tool("read_file", "Read a text file.", path="string"),
    tool(
        "write_file",
        "Create or overwrite a file; parent folders are created.",
        path="string",
        content="string",
    ),
]
READ_ONLY = TOOLS[:2]


def clip(text):
  """Truncates `text` in the middle if it exceeds `RESULT_CHARS` characters.

  Args:
    text: Tool output string to clip.

  Returns:
    The original string if within `RESULT_CHARS`, or a middle-truncated string.
  """
  if len(text) <= RESULT_CHARS:
    return text
  half = RESULT_CHARS // 2
  return (
      f"{text[:half]}\n[... {len(text) - RESULT_CHARS} characters cut"
      f" ...]\n{text[-half:]}"
  )


def marked(messages):
  """Returns the messages a model call sends.

  For Claude, this is a copy whose system prompt and newest message carry
  `cache_control`. The stored conversation stays as it is, so each turn marks
  its own newest message.

  Args:
    messages: The conversation so far, in OpenAI chat format.

  Returns:
    `messages` itself for other models, or the marked copy for Claude.
  """
  if not CACHE_MARK:
    return messages
  out = list(messages)
  for i in {0, len(out) - 1}:
    m, content = out[i], out[i].get("content")
    if isinstance(content, str) and content:
      out[i] = {
          **m,
          "content": [{
              "type": "text",
              "text": content,
              "cache_control": {"type": "ephemeral"},
          }],
      }
    else:
      out[i] = {**m, "cache_control": {"type": "ephemeral"}}
  return out


async def run_tool(session, fn):
  """Executes a single tool call in the task container and returns its output.

  Rewrites `fn["arguments"]` as canonical JSON (or `"{}"` if invalid) so the
  conversation history remains valid for strict endpoints. Any tool failure is
  returned as an error string for the model.

  Args:
    session: Active `taskbridge.Session` connected to the task container.
    fn: Function-call dictionary containing `name` and `arguments`.

  Returns:
    The clipped tool output or error string to send back to the model.
  """
  name = fn["name"]
  try:
    args = json.loads(fn["arguments"] or "{}")
    if not isinstance(args, dict):
      raise TypeError("not a JSON object")
    fn["arguments"] = json.dumps(args, allow_nan=False)
  except (TypeError, ValueError) as exc:
    fn["arguments"] = "{}"
    return (
        f"error: the arguments are not a JSON object ({exc}); send the call"
        " again"
    )
  try:
    if name == "bash":
      result = await session.exec(args["command"])
      return clip(f"exit code {result['exit_code']}\n{result['output']}")
    if name == "read_file":
      return clip(
          (await session.read_file(args["path"])).decode("utf-8", "replace")
      )
    if name == "write_file":
      return (
          f"wrote {await session.write_file(args['path'], args['content'])}"
          f" bytes to {args['path']}"
      )
    return f"error: there is no tool named {name}"
  # ValueError: content with an unpaired surrogate
  except (taskbridge.TaskError, KeyError, ValueError) as exc:
    return f"error: {type(exc).__name__}: {exc}"


async def recover(session, messages, exc, waits, until):
  """Handles a failed model call and returns whether to retry.

  On a 400 context-overflow error, shortens the oldest tool results. On a rate
  limit, server error, or connection drop, sleeps for the next interval in
  `RETRY_WAITS` (capped at the step's wrap-up deadline). Errors are logged
  rather than added to the conversation.

  Args:
    session: Active `taskbridge.Session` for the task.
    messages: The conversation, shortened in place when the context is full.
    exc: The `openai.APIError` the call raised.
    waits: Iterator over the remaining intervals in `RETRY_WAITS`.
    until: Seconds before the time limit at which the step wraps up.

  Returns:
    `True` to retry the call, `False` to re-raise.
  """
  status = getattr(exc, "status_code", None)  # None: no HTTP answer
  if status == 400 and CONTEXT_FULL.search(str(exc)):
    return await shorten(session, messages)
  wait = next(waits, None)
  if wait is None or not (
      status is None or status in (408, 409, 429) or status >= 500
  ):
    return False
  left = session.time_left()
  if left is not None and left > until:
    wait = min(wait, left - until)
  await session.log(
      f"model call failed ({str(exc)[:200]}); again in {wait:.0f} s"
  )
  await asyncio.sleep(wait)
  return True


async def shorten(session, messages):
  """Truncates the older half of long tool results to `CUT_KEEP` characters.

  Repeated calls truncate progressively newer results. Claude's thinking blocks
  are kept intact because each block's signature is self-contained and Claude
  rejects tool loops if the latest assistant turn loses its thinking block.

  Args:
    session: Active `taskbridge.Session` for the task.
    messages: The conversation, modified in place.

  Returns:
    Whether any tool result was truncated.
  """
  long = [
      n
      for n, m in enumerate(messages)
      if m["role"] == "tool" and len(m["content"]) > 2 * CUT_KEEP
  ]
  if not long:
    return False
  cut = long[: max(1, len(long) // 2)]
  for n in cut:
    messages[n]["content"] = (
        messages[n]["content"][:CUT_KEEP]
        + "\n[... cut to save context; run the tool again if needed]"
    )
  await session.log(f"context full: cut {len(cut)} old tool results")
  return True


def conversation(system, session, prompt):
  """Creates the initial `[system, user]` message list for a role.

  Args:
    system: System prompt template containing `{workdir}`.
    session: Active `taskbridge.Session` providing `workdir`.
    prompt: Initial user message content.

  Returns:
    A two-element list of OpenAI chat message dictionaries.
  """
  return [
      {"role": "system", "content": system.format(workdir=session.workdir)},
      {"role": "user", "content": prompt},
  ]


async def agent(session, messages, tools, until, final=False, max_calls=0):
  """Runs the tool-calling loop on `messages` until the model answers.

  Prompts the model to wrap up immediately once fewer than `until` seconds
  remain on the task clock. When `final` is `True`, updates
  `session.final_message` with each non-empty response.

  Args:
    session: Active `taskbridge.Session` for the task.
    messages: Mutable conversation history list.
    tools: List of OpenAI tool definitions available to this role.
    until: Remaining task time threshold (in seconds) at which this step wraps
      up.
    final: Whether to record responses in `session.final_message`.
    max_calls: Model calls this step may use before it must wrap up (0 = no
      cap).

  Returns:
    The final text response produced by this agent step.
  """
  global _calls
  used = 0  # this step's own successful model calls
  # head: the start of an answer cut off at the output limit
  nudges, head, waits = 0, "", iter(RETRY_WAITS)
  last_model, sig_retried = None, False
  while True:
    left = session.time_left()  # None when the task has no time limit
    over_budget = (
        bool(CALL_BUDGET) and _calls >= CALL_BUDGET - _reserve
    ) or (
        bool(max_calls) and used >= max_calls
    )
    wrap_up = over_budget or (left is not None and left < until)
    if wrap_up and messages[-1:] != [WRAP_UP]:  # asked once, also on a retry
      messages.append(dict(WRAP_UP))
    # A call still running when the wrap-up starts is stopped. The wrap-up call
    # itself gets at most WRAP_UP_SEC and stops at the time limit; if it takes
    # longer, the step returns head, its answer so far.
    if left is None:
      timeout = None
    elif wrap_up:
      timeout = min(WRAP_UP_SEC, left)
    else:
      timeout = left - until
    model = pick_model()
    if model is None:  # every free model is cooling down
      wait, all_daily = cooldown_left()
      if all_daily:
        raise QuotaExhausted(
            "every free model has used up its daily quota; run again later"
        )
      await session.log(f"all models cooling down; waiting {wait:.0f} s")
      await asyncio.sleep(min(max(wait, 1), 120))
      continue
    if last_model is not None and model != last_model:
      bypass_signatures(messages)
      await session.log(f"switching model: {last_model} -> {model}")
    last_model = model
    try:
      reply = await asyncio.wait_for(
          client.chat.completions.create(
              model=model,
              messages=marked(messages),
              tools=tools,
              tool_choice="none" if wrap_up else "auto",
              max_completion_tokens=MAX_OUTPUT_TOKENS,
              # the kit's sample sends it to every model; Gemma (free-tier
              # local runs only) may not accept it
              **(
                  {"reasoning_effort": EFFORT}
                  if "gemma" not in model.lower()
                  else {}
              ),
          ),
          timeout,
      )
    except asyncio.TimeoutError:
      if wrap_up:
        return head
      continue
    except openai.APIError as exc:
      why = cool_down(model, exc) if FREE_MODE else None
      if why:
        await session.log(f"{model}: {why}; {str(exc)[:120]}")
        continue
      if (
          getattr(exc, "status_code", None) == 400
          and "signature" in str(exc).lower()
          and not sig_retried
      ):
        sig_retried = True
        bypass_signatures(messages)
        await session.log("rejected thought signature; retrying with bypass")
        continue
      if await recover(session, messages, exc, waits, until):
        continue
      raise
    waits = iter(RETRY_WAITS)
    _calls += 1
    used += 1
    if reply.usage:
      details = getattr(reply.usage, "prompt_tokens_details", None)
      await session.usage(
          model,
          reply.usage.prompt_tokens,
          reply.usage.completion_tokens,
          getattr(details, "cached_tokens", 0) or 0,
      )
    message, cut = (
        reply.choices[0].message,
        reply.choices[0].finish_reason == "length",
    )
    text = head + (message.content or "")
    if final and text:
      session.final_message = text
    # sent back as returned: Gemini refuses a tool call without its thought
    # signature
    turn = message.model_dump(exclude_none=True)
    if wrap_up or not message.tool_calls:
      turn.pop("tool_calls", None)  # calls made at the wrap-up are not run
      if message.content:
        # a fix round, or the request to go on after a cut-off reply, continues
        # from this answer
        messages.append(turn)
      if wrap_up or (message.content and not cut) or nudges == MAX_NUDGES:
        return text
      nudges, head = nudges + 1, text
      messages.append({
          "role": "user",
          "content": (
              "Your reply was cut off; continue where it stopped."
              if cut
              else "Continue, and finish with your answer."
          ),
      })
      continue
    nudges, head = 0, ""
    messages.append(turn)
    for call in turn["tool_calls"]:
      await session.log(
          f"{call['function']['name']} {call['function']['arguments'][:200]}"
      )
      content = await run_tool(session, call["function"])
      messages.append(
          {"role": "tool", "tool_call_id": call["id"], "content": content}
      )
    if left is not None:
      messages[-1]["content"] += (
          f"\n[{int((session.time_left() - until) // 60)} minutes left for this"
          " step]"
      )
    if BUDGET_HINTS and CALL_BUDGET:
      messages[-1]["content"] += (
          f"\n[model calls left: {max(0, CALL_BUDGET - _calls)}]"
      )


CHECK_PATH, BASELINE_PATH = "/tmp/prefinish_check.py", "/tmp/prefinish_base.json"


async def snapshot_outputs(session):
  """Records the deliverable files present before the run starts (never raises).

  The check then looks only at files the agent created or changed, so untouched
  templates never count, and a task that keeps its deliverables elsewhere never
  raises a false alarm.
  """
  try:
    await session.write_file(CHECK_PATH, CHECK_SCRIPT)
    await session.exec(
        f"python3 {CHECK_PATH} {shlex.quote(session.workdir)} --snapshot"
        f" {BASELINE_PATH}"
    )
  except taskbridge.TaskError as exc:
    await session.log(f"prefinish snapshot failed: {exc}")


async def run_check(session):
  """Runs `CHECK_SCRIPT` on new or changed deliverables; returns (problems, report)."""
  try:
    await session.write_file(CHECK_PATH, CHECK_SCRIPT)
    result = await session.exec(
        f"python3 {CHECK_PATH} {shlex.quote(session.workdir)} --baseline"
        f" {BASELINE_PATH}"
    )
  except taskbridge.TaskError as exc:
    return False, f"check could not run: {exc}"
  report = result["output"].strip()
  return "PROBLEMS:" in report, report


async def prefinish(session, work, summary):
  """Checks new or changed deliverables and gives the worker one repair round.

  Args:
    session: Active `taskbridge.Session` for the task.
    work: The worker's conversation, extended when a repair round runs.
    summary: The worker's summary so far.

  Returns:
    The worker's summary, updated after a repair round.
  """
  found, report = await run_check(session)
  await session.log(f"prefinish check: {report[:600]}")
  if not found:
    return summary
  if CALL_BUDGET and CALL_BUDGET - _calls < PREFINISH_MIN_CALLS:
    await session.log("prefinish check: problems found, too few calls left")
    return summary
  work.append({
      "role": "user",
      "content": (
          "An automatic check opened the deliverable files you created or"
          f" changed and found these problems:\n{report}\n\nFix every problem"
          " (for an Office file,"
          " write it with the python-docx or openpyxl library, not as plain"
          " text), open each file again to check it, then reply with your"
          " updated summary."
      ),
  })
  # the repair may use up to PREFINISH_REPAIR_CALLS of the calls kept back for
  # the register step
  global _reserve
  kept, _reserve = _reserve, max(0, _reserve - PREFINISH_REPAIR_CALLS)
  try:
    summary = (
        await agent(session, work, TOOLS, WRAP_UP_SEC, final=True) or summary
    )
  finally:
    _reserve = kept
  found, report = await run_check(session)
  await session.log(
      f"prefinish check after repair ({'problems' if found else 'ok'}):"
      f" {report[:600]}"
  )
  return summary


async def solve(session):
  """Executes the planner, worker, and verifier loop for `session`.

  Args:
    session: Active `taskbridge.Session` for the task.

  Returns:
    The final summary message from the worker.
  """
  global _calls, _reserve
  _calls = 0  # CALL_BUDGET counts per task
  _reserve = REGISTER_RESERVE if REGISTER_STEP and CALL_BUDGET else 0
  total = session.time_left()
  if PREFINISH_CHECK:
    await snapshot_outputs(session)

  def until(share):
    """Computes the remaining seconds when `share` of total task time is left.

    Args:
      share: Fraction of total task time remaining (`0.0` to `1.0`).

    Returns:
      Remaining seconds threshold, or `0` if the task has no time limit.
    """
    return 0 if total is None else total * share

  def time_for(wrap_up):
    """Checks whether at least `MIN_STEP_SEC` remains before `wrap_up`.

    Args:
      wrap_up: Remaining seconds threshold at which the next step wraps up.

    Returns:
      `True` if there is no deadline or at least `MIN_STEP_SEC` before
      `wrap_up`.
    """
    left = session.time_left()
    return left is None or left - wrap_up >= MIN_STEP_SEC

  task = session.instruction
  plan = await agent(
      session,
      conversation(PLANNER, session, task),
      READ_ONLY,
      until(1 - PLAN_SHARE),
      max_calls=PLANNER_CALLS,
  )
  await session.log(f"plan: {plan[:1000]}")
  work = conversation(WORKER, session, f"{task}\n\n## Plan\n{plan}")
  summary = await agent(session, work, TOOLS, until(CHECK_SHARE), final=True)
  if PREFINISH_CHECK:
    summary = await prefinish(session, work, summary)
  if REGISTER_STEP and _reserve:
    _reserve = 0  # the reserved calls are for this step
    await session.log(f"register step: {CALL_BUDGET - _calls} calls left")
    work.append({"role": "user", "content": REGISTER_PROMPT})
    summary = (
        await agent(session, work, TOOLS, WRAP_UP_SEC, final=True) or summary
    )
    if PREFINISH_CHECK:  # log only: whether the files are sound at the end
      found, report = await run_check(session)
      await session.log(
          f"prefinish check after register step ({'problems' if found else 'ok'}):"
          f" {report[:600]}"
      )
  for _ in range(MAX_FIX_ROUNDS):
    if not time_for(until(CHECK_SHARE / 2)) or (
        CALL_BUDGET and _calls >= CALL_BUDGET
    ):
      break
    review = (
        f"## Task\n{task}\n\n## Plan\n{plan}\n\n## The engineer's"
        f" summary\n{summary}"
    )
    verdict = await agent(
        session,
        conversation(VERIFIER, session, review),
        READ_ONLY,
        until(CHECK_SHARE / 2),
    )
    await session.log(f"verifier: {verdict[:1000]}")
    # PASS alone in any letter case (Markdown emphasis and a full stop aside),
    # or an empty reply, names no gaps
    if verdict.strip("*_. \r\n\t").upper() in ("", "PASS") or not time_for(
        WRAP_UP_SEC
    ):
      break
    work.append({
        "role": "user",
        "content": (
            "A reviewer checked your files and found these"
            f" gaps:\n{verdict}\n\nFix them, then reply with your updated"
            " summary."
        ),
    })
    summary = (
        await agent(session, work, TOOLS, WRAP_UP_SEC, final=True) or summary
    )
  return summary or session.final_message


if __name__ == "__main__":
  taskbridge.run(solve)
