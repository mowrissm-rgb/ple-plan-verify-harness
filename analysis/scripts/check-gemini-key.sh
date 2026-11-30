#!/usr/bin/env bash
# Verifies GEMINI_API_KEY from ~/ple/local.env without printing it; lists models that support generateContent.
set -uo pipefail
set -a; source "$HOME/ple/local.env"; set +a
echo "length: ${#GEMINI_API_KEY}  prefix kind: $(cut -c1-4 <<<"$GEMINI_API_KEY" | sed -E 's/[A-Za-z0-9]/x/g; s/^xxxx$/4 plain chars/')  has spaces: $([[ $GEMINI_API_KEY == *" "* ]] && echo yes || echo no)"
code=$(curl -s -o /tmp/gm.json -w '%{http_code}' -H "x-goog-api-key: $GEMINI_API_KEY" "https://generativelanguage.googleapis.com/v1beta/models?pageSize=200")
echo "models list http: $code"
if [ "$code" = 200 ]; then
  python3 - <<'PY'
import json
d = json.load(open("/tmp/gm.json"))
names = [m["name"].split("/")[-1] for m in d.get("models", []) if "generateContent" in m.get("supportedGenerationMethods", [])]
print(len(names), "models support generateContent:")
for n in sorted(names): print(" ", n)
PY
else
  python3 -c 'import json;print(json.load(open("/tmp/gm.json")).get("error",{}).get("message","")[:300])'
fi
rm -f /tmp/gm.json
