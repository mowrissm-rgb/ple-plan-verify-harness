#!/usr/bin/env bash
# Sends one tiny request to several Gemini models and reports status + latency (key is never printed).
set -uo pipefail
set -a; source "$HOME/ple/local.env"; set +a
for m in "$@"; do
  start=$(date +%s.%N)
  code=$(curl -s -m 60 -o /tmp/probe.json -w '%{http_code}' \
    -H "x-goog-api-key: $GEMINI_API_KEY" -H 'Content-Type: application/json' \
    -d '{"contents":[{"parts":[{"text":"Reply with the single word: ok"}]}]}' \
    "https://generativelanguage.googleapis.com/v1beta/models/${m}:generateContent")
  end=$(date +%s.%N)
  printf '%-34s http=%s  %.1fs  ' "$m" "$code" "$(echo "$end - $start" | bc)"
  python3 -c 'import json
try:
    d=json.load(open("/tmp/probe.json"))
    if "error" in d: print(d["error"].get("status"), "-", d["error"].get("message","")[:90].replace("\n"," "))
    else: print("OK:", d["candidates"][0]["content"]["parts"][-1].get("text","").strip()[:20])
except Exception as e: print("no json", e)'
done
rm -f /tmp/probe.json
