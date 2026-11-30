#!/usr/bin/env bash
# Marks ablation rows that never ran the model (status "not started"/harness error with <=2 calls) as INVALID-.
set -euo pipefail
f=/mnt/d/ple-harness/ablations.csv
python3 - "$f" <<'PY'
import csv, sys
p = sys.argv[1]
rows = list(csv.reader(open(p)))
hdr, body = rows[0], rows[1:]
ci, si, ki = hdr.index("config"), hdr.index("status"), hdr.index("model_calls")
n = 0
for r in body:
    calls = int(r[ki]) if r[ki].isdigit() else 0
    if r[ci].startswith("model-") and not r[ci].startswith("INVALID-") and (r[si].startswith("not start") or calls <= 2):
        r[ci] = "INVALID-" + r[ci]; n += 1
csv.writer(open(p, "w", newline="")).writerows([hdr] + body)
print("marked invalid:", n)
PY
bash /mnt/d/ple-harness/scripts/show-ablations.py 2>/dev/null || python3 /mnt/d/ple-harness/scripts/show-ablations.py | tail -6
