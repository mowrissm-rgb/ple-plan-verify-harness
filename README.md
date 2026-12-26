# Entry for Physical-Engineering's Last Exam: Antigravity CLI on Gemini 4 Argon, plus a pre-finish file check

The submitted harness is the kit's `agy-gemini` sample (Antigravity CLI, headless, with the task container exposed
over MCP) on `google-cloud/gemini-4-argon`, plus a deterministic pre-finish check that gives agy one repair run when a
deliverable it wrote is broken.

## Why Argon, and what was wrong before

My previous commit (`c7834bc`) declared `google-cloud/gemini-4-neon`. On 2026-12-22 the organizers updated the kit
(commit `40357c9`): the pinned agy 1.4.10 runs Neon as a custom `-byom` model and sends a dynamic thinking budget, which
they say Neon rejects with HTTP `400`. I could not reproduce this, because I have no billed Google Cloud project, but it
describes that commit exactly, so I replaced it. The kit names Argon as a model this sample supports: agy 1.4.10 has it
built in, so it does not take the custom-model path and `AGY_EFFORT: "high"` applies.

The organizers' public leaderboard (ple-bench.com/leaderboard, mean of 3 runs on the 56 hidden tasks, read 2026-12-26)
gives agy + Argon 0.406. That is their run, not mine.

## What I changed in the kit's agy-gemini sample

1. `model_api: google-cloud/gemini-4-argon`.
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

- Never run on Gemini 4 Argon: that needs a billed Google Cloud project, and Argon is closed to new users on the free AI
  Studio tier.
- `artifacts/` come from my earlier plan-verify harness on free Gemini models, not from this harness or Argon, so
  `kit artifacts` warns that the manifest does not match. Only 6 of 29 dev tasks have artifacts.
- The exporter's optional `trajectory.json` files are removed, because they contain the full dev-task prompts. They are
  never graded. No other file in `artifacts/` was changed.
- `kit check`: `submission.yaml`, the file list and the build pass; the model step fails without a google-cloud proxy.
- Smoke run on free `gemini/gemini-3.1-flash-lite` (`roof-deck-design`), before the switch to Argon: agy used the task
  tools for 11.5 minutes, resumed 3 times after rate limits, the check ran and the task ended cleanly. The free tier's
  250k input-tokens-per-minute limit stopped agy before it wrote a deliverable (score 0), so it proves the plumbing,
  not the score.

## Tests (offline, no model)

- `analysis/scripts/test-v2-flow.py` (13 checks): fake agy and fake container; a good new file gives one run even
  next to an untouched broken-looking template; no new file or no `output/` folder never triggers a repair; a
  plain-text `.xlsx` triggers exactly one repair run in the same conversation; a persisting problem does not loop.
- `analysis/scripts/test-model-path.py`: Argon uses agy's built-in model name and no custom-model entry, while Neon,
  Carbon, Hydrogen and Helium would take the custom path.
- The check flags the broken files in 3 real past submissions and passes the good ones (`check-real-zips.py`).
- Scripts named `test-pv-*`, `test-claude-path.py`, `test-failover.py` and `test-register-flow.py` test the earlier
  plan-verify harness and are kept for the record.

## Layout

- `submission.yaml`, `serve.py`, `task_mcp.py`, `taskbridge.py`, `install.sh`, `requirements.txt`,
  `prefinish_check.py`: the harness.
- `artifacts/`: dev-set outputs exported by the kit (from the earlier harness; see above).
- `analysis/`: the earlier writeup draft, figures, `ablations.csv`, `failure-breakdown.csv` and scripts. No task files.

Licensed under Apache 2.0 (see `LICENSE`).
