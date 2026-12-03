# plan-verify with free-tier tooling: entry for Physical-Engineering's Last Exam

This is the kit's `plan-verify` harness (planner, worker and verifier in separate conversations, with one fix
round) plus changes I made to run it on free Google AI Studio quota. The submitted model is
`google-cloud/claude-opus-5-5`, with no call budget and no failover pool.

## What is different from the kit's sample

Run `diff -u <kit>/sample_submissions/plan-verify/serve.py serve.py` for the exact changes.

| Change | Default | Submitted |
|---|---|---|
| Model failover pool (`FREE_MODELS`), with per-day, per-minute and busy cooldowns | off (one model) | off |
| Per-task call budget (`CALL_BUDGET`) and reserved calls for a register step (`REGISTER_STEP`) | off | off |
| Pre-finish check (`PREFINISH_CHECK`): snapshots the deliverable folders at the start, then opens only the files the agent created or changed and allows one repair round if one is empty or unreadable; a missing or unchanged folder is never a problem | off | **on** |
| `MAX_FIX_ROUNDS` and `SDK_RETRIES` read from the environment | 2 and 5, as in the sample | 2 and 5 |

With one model the harness behaves as the sample does. Offline tests of that, of the pool and of both new steps are in
`analysis/scripts/` (`test-claude-path.py`, `test-failover.py`, `test-register-flow.py`, `test-prefinish.py`).

## Honest status

* The dev artifacts in `artifacts/` come from 6 of the 29 dev tasks, run locally on free Gemini models
  (mostly `gemini-3.1-flash-lite`) with a 60-call budget. The other 23 tasks have no artifacts and score 0.
* They were produced by earlier versions of this harness and a different model, so `kit artifacts` warns that the
  manifest does not match this commit.
* Dev scores were 0.00 to 0.11 and no run passed a hard-requirement set. Run-to-run noise on the same
  configuration was as large as any difference between variants.
* The submitted configuration has never run end to end: it needs a billed Google Cloud project, which I did not have.

## Layout

* `submission.yaml`, `serve.py`, `taskbridge.py`, `requirements.txt`: the harness.
* `artifacts/`: dev-set outputs exported by the kit.
* `analysis/`: the Kaggle Writeup (`WRITEUP.md`), figures, `ablations.csv` (every run, invalid ones prefixed
  `INVALID-`), `failure-breakdown.csv` and the scripts that produced them. The scripts expect my WSL setup and are
  for reference. No task files are included, per the dataset terms.

Licensed under Apache 2.0 (see `LICENSE`).