#!/usr/bin/env bash
# Run with sudo inside Ubuntu WSL. Loads the nftables fib modules Harbor's egress sidecar needs
# (including the inet/ipv6 ones, available since kernel 6.18), and makes them load on every boot.
set -euo pipefail
mods="nft_fib nft_fib_ipv4 nft_fib_ipv6 nft_fib_inet"
for m in $mods; do modprobe "$m"; done
printf '%s\n' $mods > /etc/modules-load.d/nft-fib.conf
echo "loaded:"; lsmod | grep -E '^nft_fib' || true
echo "boot config written: /etc/modules-load.d/nft-fib.conf"
