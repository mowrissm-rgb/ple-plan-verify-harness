# Entry for Physical-Engineering's Last Exam: Antigravity CLI on Gemini 4 Neon, plus a pre-finish file check

The submitted harness is the kit's `agy-gemini` sample (Antigravity CLI, headless, with the task container exposed
over MCP) on `google-cloud/gemini-4-neon`, plus a deterministic pre-finish check that gives agy one repair run when a
deliverable it wrote is broken.

## Why this base and model

The organizers' public leaderboard (ple-bench.com, mean of 3 runs on the 56 hidden tasks) reports Gemini 4 Neon with
agy at 0.507 for $10.13/task, ahead of Claude Opus 5.5 with any listed harness (0.464-0.486, $12.87-$42.32/task).
agy is the only one of Neon's top harnesses shipped as a kit sample. My earlier entry (kit plan-verify on Opus 5.5,
commit `9a176e3`) is not on the leaderboard and was never run on its model.

## What I changed in the kit's agy-gemini sample

1. `model_api: google-cloud/gemini-4-neon`; agy registers it as a custom `-byom` model with a 1M-token budget.
2. `prefinish_check.py` + `PREFINISH_CHECK=1`: before agy starts, the harness records the files in the known
   deliverable places (`<workdir>/output`, `<workdir>/*/output`, `<workdir>/*/submission`, `/app/output`,
   `/app/files/*/submission`). After agy answers, a script with no model call opens only the files agy created or
   changed (including members of a `submission.zip`). If one is empty, unreadable, plain text with an Office
   extension, an Office document without text, or a workbook with an empty named sheet, agy gets one more run in the
   same conversation with the problem list. Untouched templates, a missing folder or an unchanged folder are never
   problems (15 of the 29 dev tasks keep deliverables outside `output/`). Placeholder text is only a warning.
3. `serve.py`: one agy run is factored into `run_once()` so the repair reuses the same code path.

Everything else (MCP bridge, stall and rate-limit resume, compaction, effort) is the kit sample; see
`README.agy-sample.md`.

## Honest status

- Never run on Gemini 4 Neon: that needs a billed Google Cloud project, which I do not have, and the free AI Studio
  tier returned 429 for every Gemini 4 model.
- `artifacts/` come from my earlier plan-verify harness on free Gemini models, not from this harness or Neon, so
  `kit artifacts` warns that the manifest does not match. Only 6 of 29 dev tasks have artifacts.
- `kit check`: `submission.yaml`, the file list and the build pass; the model step fails without a google-cloud proxy.
- Smoke run on free `gemini/gemini-3.1-flash-lite` (`roof-deck-design`): the harness started, agy used the task
  tools for 11.5 minutes, resumed 3 times after rate limits, the check ran and the task ended cleanly. The free tier's
  250k input-tokens-per-minute limit stopped agy before it wrote a deliverable (score 0), so it proves the plumbing,
  not the score.
- Neon is not in agy 1.4.10's built-in list, so it runs as `-byom` with an assumed 1,048,576-token window
  (`AGY_CONTEXT_WINDOW` overrides it).

## Tests (offline, no model)

- `analysis/scripts/test-v2-flow.py` (13 checks): fake agy and fake container; a good new file gives one run even
  next to an untouched broken-looking template; no new file or no `output/` folder never triggers a repair; a
  plain-text `.xlsx` triggers exactly one repair run in the same conversation; a persisting problem does not loop.
- The check flags the broken files in 3 real past submissions and passes the good ones (`check-real-zips.py`).
- Scripts named `test-pv-*`, `test-claude-path.py`, `test-failover.py` and `test-register-flow.py` test the earlier
  plan-verify harness and are kept for the record.

## Layout

- `submission.yaml`, `serve.py`, `task_mcp.py`, `taskbridge.py`, `install.sh`, `requirements.txt`,
  `prefinish_check.py`: the harness.
- `artifacts/`: dev-set outputs exported by the kit (from the earlier harness; see above).
- `analysis/`: the earlier writeup draft, figures, `ablations.csv`, `failure-breakdown.csv` and scripts. No task files.

Licensed under Apache 2.0 (see `LICENSE`).
