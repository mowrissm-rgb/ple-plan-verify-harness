#!/usr/bin/env bash
# Was deck_design.xlsx written as plain text before the register step started, or by the register step?
d=$(ls -d ~/ple/runs/plan-verify-20261130-083116/attempt*/jobs/dev/roof-deck-design__*/ | head -1)
f=$d/agent/plan-verify.txt
n=$(grep -n 'register step' $f | head -1 | cut -d: -f1)
echo "register step starts at line $n of $(wc -l < $f)"
echo "--- mentions of deck_design.xlsx BEFORE the step (line, first 150 chars):"
head -n $n $f | grep -n 'harness: .*deck_design.xlsx' | cut -c1-170 | head -8
echo "--- mentions AFTER the step that write it:"
tail -n +$n $f | grep -n 'harness: .*deck_design.xlsx' | grep -E 'write_file|open\(|csv|save|to_excel|Workbook' | cut -c1-170 | head -5
echo "--- update_register.py touches xlsx?"; grep -c 'xlsx' <(grep -h 'update_register.py","content' $f) 