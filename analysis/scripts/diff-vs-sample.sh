#!/usr/bin/env bash
# Lines of the kit's plan-verify serve.py that my version removed or changed (the "-" side of the diff), with context.
cd ~/ple/sample_submissions/plan-verify
diff -u serve.py /mnt/d/ple-harness/my-harness/serve.py > /tmp/serve.diff
echo "diff size: $(wc -l < /tmp/serve.diff) lines; removed/changed lines: $(grep -c '^-[^-]' /tmp/serve.diff)"
grep -n -B3 -A6 '^-[^-]' /tmp/serve.diff | cut -c1-170 | head -150