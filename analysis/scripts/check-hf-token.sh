#!/usr/bin/env bash
# Verifies HF_TOKEN from ~/ple/local.env without printing it.
set -uo pipefail
set -a; source "$HOME/ple/local.env"; set +a
echo "length: ${#HF_TOKEN}  starts with hf_: $([[ $HF_TOKEN == hf_* ]] && echo yes || echo no)  count of 'hf_' occurrences: $(grep -o 'hf_' <<<"$HF_TOKEN" | wc -l)"
code=$(curl -s -o /tmp/whoami.json -w '%{http_code}' -H "Authorization: Bearer $HF_TOKEN" https://huggingface.co/api/whoami-v2)
echo "whoami http: $code"
[ "$code" = 200 ] && python3 -c 'import json;d=json.load(open("/tmp/whoami.json"));print("user:",d.get("name"),"| token type:",d.get("auth",{}).get("accessToken",{}).get("role"))'
code2=$(curl -s -o /dev/null -w '%{http_code}' -H "Authorization: Bearer $HF_TOKEN" https://huggingface.co/api/datasets/google/physical-engineerings-last-exam/tree/main)
echo "dataset file listing http: $code2  (200 = access works)"
rm -f /tmp/whoami.json
