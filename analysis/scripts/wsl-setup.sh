#!/usr/bin/env bash
# One-time setup inside Ubuntu WSL: repo copies on the Linux filesystem + local.env.
set -euo pipefail
export PATH="$HOME/.local/bin:$HOME/google-cloud-sdk/bin:$PATH"
cd ~

[ -d ple ] || git clone --depth 1 https://github.com/google-research/ple.git
[ -d my-harness ] || cp -r /mnt/d/ple-harness/my-harness ~/my-harness
git -C my-harness config core.autocrlf input

if [ ! -f ple/local.env ]; then
  {
    echo "MODEL_PROXY_URL=http://localhost:4000"
    echo "MODEL_PROXY_KEY=$(openssl rand -hex 24)"
    echo "# HF_TOKEN=<Hugging Face read token>"
  } > ple/local.env
  chmod 600 ple/local.env
fi
echo "local.env keys:"; cut -d= -f1 ple/local.env

cd ple
uv run python -m kit models 2>&1 | tail -15
git -C ~/my-harness status --short | head
