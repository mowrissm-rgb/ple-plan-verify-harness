#!/usr/bin/env bash
echo "uptime: $(uptime -p)"
echo "--- lsmod (nf/nft related):"
lsmod | grep -E 'nft|nf_tables|nf_' | head -20 || echo "(none matched)"
echo "--- /proc/modules count: $(wc -l < /proc/modules)"
