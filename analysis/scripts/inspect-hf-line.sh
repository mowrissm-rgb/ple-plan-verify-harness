#!/usr/bin/env bash
# Shows the shape of the HF_TOKEN line with letters/digits masked (no secret is printed).
grep '^HF_TOKEN=' "$HOME/ple/local.env" | sed -E 's/[A-Za-z0-9]/x/g; s/^xxxxxxxx=//'
echo "--- first 3 chars kind:"
grep '^HF_TOKEN=' "$HOME/ple/local.env" | cut -d= -f2- | cut -c1-3 | sed -E 's/hf_/hf_ (looks right)/'
