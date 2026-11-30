#!/usr/bin/env bash
uname -r
if [ -r /proc/config.gz ]; then zcat /proc/config.gz | grep -E 'CONFIG_NFT_FIB|CONFIG_NF_TABLES='; else echo "no /proc/config.gz"; fi
echo "--- modules named nft_fib on disk:"; find /lib/modules -name 'nft_fib*' 2>/dev/null | head
echo "--- currently loaded:"; lsmod | grep -E '^nft_fib' || echo "(none loaded)"
echo "--- docker:"; docker version --format 'client {{.Client.Version}} / server {{.Server.Version}}' 2>&1 | head -2
