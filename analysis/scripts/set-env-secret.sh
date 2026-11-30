#!/usr/bin/env bash
# Usage (run in an interactive terminal):  bash set-env-secret.sh HF_TOKEN
# Asks for the value with hidden input and stores NAME=value in ~/ple/local.env (chmod 600).
set -euo pipefail
name="${1:?usage: $0 NAME}"
env_file="$HOME/ple/local.env"
[ -f "$env_file" ] || { echo "missing $env_file"; exit 1; }
read -r -s -p "Paste value for $name (input hidden), then press Enter: " value
echo
[ -n "$value" ] || { echo "empty value, nothing saved"; exit 1; }
tmp="$(mktemp)"
grep -v -E "^#? ?${name}=" "$env_file" > "$tmp" || true
printf '%s=%s\n' "$name" "$value" >> "$tmp"
cat "$tmp" > "$env_file" && rm -f "$tmp"
chmod 600 "$env_file"
echo "Saved $name (${#value} characters). Keys now in local.env:"
cut -d= -f1 "$env_file"
