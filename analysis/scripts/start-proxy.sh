#!/usr/bin/env bash
# Run INSIDE Ubuntu WSL. Starts the local LiteLLM proxy that serves the google-cloud/<id> models from
# Vertex AI in YOUR Google Cloud project (billed to that project).
#   First time:  gcloud auth application-default login --no-launch-browser
#   Then:        bash /mnt/d/ple-harness/scripts/start-proxy.sh <your-gcp-project-id>
set -euo pipefail
export PATH="$HOME/.local/bin:$HOME/google-cloud-sdk/bin:$PATH"
[ $# -eq 1 ] || { echo "usage: $0 <gcp-project-id>"; exit 1; }
export VERTEXAI_PROJECT="$1"
set -a; source "$HOME/ple/local.env"; set +a   # MODEL_PROXY_KEY
cd "$HOME/ple"
exec kit/model_proxy/start.sh
