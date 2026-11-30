#!/usr/bin/env bash
# Sends one tiny tool-free chat request per model to the Hugging Face router (token never printed).
set -uo pipefail
set -a; source "$HOME/ple/local.env"; set +a
for m in "$@"; do
  start=$(date +%s.%N)
  code=$(curl -s -m 90 -o /tmp/hf.json -w '%{http_code}' \
    -H "Authorization: Bearer $HF_TOKEN" -H 'Content-Type: application/json' \
    -d "{\"model\":\"$m\",\"messages\":[{\"role\":\"user\",\"content\":\"Reply with the single word: ok\"}],\"max_tokens\":200}" \
    https://router.huggingface.co/v1/chat/completions)
  end=$(date +%s.%N)
  printf '%-40s http=%s  %.1fs  ' "$m" "$code" "$(echo "$end - $start" | bc)"
  python3 -c 'import json
try:
    d=json.load(open("/tmp/hf.json"))
    if "error" in d: print("ERR:", str(d["error"])[:200].replace("\n"," "))
    else: print("OK:", (d["choices"][0]["message"].get("content") or "")[:30].strip().replace("\n"," "), "| usage:", d.get("usage"))
except Exception as e: print("no json:", open("/tmp/hf.json").read()[:200])'
done
rm -f /tmp/hf.json
