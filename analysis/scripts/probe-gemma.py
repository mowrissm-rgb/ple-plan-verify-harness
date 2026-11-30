#!/usr/bin/env python3
"""One tiny request to the pinned Gemma model; prints status and the quota fields of any 429. Never prints the key."""
import json, os, re, sys, urllib.request, urllib.error

env = {}
for ln in open(os.path.expanduser("~/ple/local.env")):
    if "=" in ln and not ln.startswith("#"):
        k, v = ln.strip().split("=", 1)
        env[k] = v.strip('"')
key = env["GEMINI_API_KEY"]
model = sys.argv[1] if len(sys.argv) > 1 else "gemma-4-26b-a4b-it"
url = "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
body = json.dumps({"model": model, "messages": [{"role": "user", "content": "Say ok."}], "max_tokens": 8}).encode()
req = urllib.request.Request(url, body, {"Authorization": "Bearer " + key, "Content-Type": "application/json"})
try:
    r = urllib.request.urlopen(req, timeout=60)
    print(model, "HTTP", r.status, r.read().decode()[:300])
except urllib.error.HTTPError as e:
    txt = e.read().decode(errors="replace")
    txt = txt.replace(key, "<key>")
    print(model, "HTTP", e.code)
    for m in re.findall(r'"(?:quotaMetric|quotaId|quotaValue|retryDelay|model)"\s*:\s*"[^"]*"', txt):
        print("  ", m)
    print("  message:", re.sub(r"\s+", " ", txt)[:500])
