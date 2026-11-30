#!/usr/bin/env bash
# Assembles ~/my-harness for the final commit: README, analysis/ folder (no personal files, no logs), then shows what git sees.
set -euo pipefail
H=~/my-harness; D=/mnt/d/ple-harness
cp $D/submission-final/README.md $H/README.md
rm -rf $H/analysis; mkdir -p $H/analysis/scripts $H/analysis/figures
for f in $D/scripts/*; do
  case "$(basename $f)" in scan-secrets.sh|finalize-recon*.sh|install-and-check.sh|cleanup-after-run.sh|memwatch.sh) continue;; esac
  cp "$f" $H/analysis/scripts/
done
cp $D/ablations.csv $D/failure-breakdown.csv $H/analysis/
cp $D/figures/fig1_architecture.png $D/figures/fig2_score_vs_cost.png $D/figures/fig3_failure_breakdown.png $H/analysis/figures/
# the repo copy of the Writeup cannot contain its own commit SHA or URL
sed -e 's#^> Repo: .*#> Repo and commit: see the Kaggle Writeup. Submitted model_api: `google-cloud/claude-opus-5-5`#' $D/WRITEUP.md > $H/analysis/WRITEUP.md
cp $D/my-harness/serve.py $H/serve.py
find $H -name __pycache__ -type d -prune -exec rm -rf {} +
echo "files in analysis: $(find $H/analysis -type f | wc -l); scripts: $(ls $H/analysis/scripts | wc -l)"
cd $H && git status --short | head -20; du -sh $H --exclude=.git | tail -1