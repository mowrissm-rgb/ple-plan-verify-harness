# A free-quota plan-verify harness for PLE: what 60 calls buy, and why noise dominates

> DRAFT v1 (2026-11-29).
> Repo and commit: see the Kaggle Writeup. Submitted model_api: `google-cloud/claude-opus-5-5`

## Headline finding

On the dev tasks I ran, a planner → worker → verifier harness on free-tier Gemini models scores between 0.00 and 0.11, and the difference between two runs of the *same* configuration (0.029 vs 0.110 on `roof-deck-design`) is as large as the difference between any two harness variants I tried. The honest conclusion so far is that **run-to-run noise, not harness design, is the main driver of dev scores at this budget**, so single-run comparisons of harness changes are not trustworthy. I report what I measured, what I could not measure, and why.

## Setup and constraints

- **No paid access.** All development used free Google AI Studio keys (roughly 20 requests per day per model), run locally in WSL2 with the kit's Harbor runner and egress sidecar. The submitted entry uses `google-cloud/claude-opus-5-5`, which I could not test (no billed Google Cloud project), so none of these scores predicts Stage 2.- **Harness base.** I started from the kit's `plan-verify` sample: a planner reads the task and writes a plan, a worker executes it with `bash`, `read_file` and `write_file`, and a verifier checks the outputs and can send the worker back for a fix round.
- **Tasks run so far.** Six of the 29 dev tasks have been run: `wind-diaphragm-shear`, `seismic-diaphragm-shear`, `roof-deck-design` (14 runs), plus `division-26-specifications`, `cooling-water-flush-plan`, `heat-rejection-life-cycle-cost` (one run each, 2026-11-29). All are checks-graded, which avoids spending free quota on an LLM judge. The other 23 dev tasks have no artifacts, so they score 0 in the dev score.

## Harness additions (all driven by the free-quota constraint)

1. **Model failover pool.** On a 429 or 503 the harness switches to the next model in a pool; it distinguishes per-minute from per-day quota (long vs short cooldown) and stops cleanly with a `QuotaExhausted` error when every model is spent. Switching models mid-conversation broke Gemini's thought-signature validation, so the harness retries once with a documented signature bypass. Twelve offline tests cover the failover logic.
2. **Per-task call budget** (`CALL_BUDGET`, default 60) so one task cannot drain the daily allowance; when the budget is nearly spent the agent is told to wrap up and write its outputs.
3. **Fix rounds** limited to one, for the same reason.
4. **Run time limit** of 45 minutes per run, with container cleanup, after one Harbor trial hung for three hours.

**Submitted configuration.** The free-tier work-arounds are off: one declared model, no call budget, the kit's two fix rounds, and `PREFINISH_CHECK=1`. With one model the harness behaves like the kit's `plan-verify` sample; I diffed and tested that offline, but this configuration has never run end to end.

**Figure 1 (architecture)** is in `figures/fig1_architecture.png`: the sandbox with its egress sidecar, the planner → worker → verifier loop with its single fix round, the shared call budget, and the failover pool in front of the model API. The planner also makes tool calls to read files, which the figure simplifies.

## What I measured

All rows below are single runs from `ablations.csv`; scores are the task score in [0, 1].

| Experiment | Task | Result |
|---|---|---|
| Baseline (failover pool, 60 calls) | wind-diaphragm-shear | 0.000 |
| Baseline | seismic-diaphragm-shear | 0.059 |
| Baseline | roof-deck-design | 0.110 |
| Baseline, repeated | roof-deck-design | 0.029 |
| Planner capped at 8 calls | roof-deck-design | 0.043 |
| Budget hints in prompts (4 runs) | roof-deck + seismic | 0.038, 0.059, 0.000, 0.000 |
| Call budget 30 / 60 / 120 / 240 | roof-deck-design | 0.000 / (0.03–0.11) / 0.029 / 0.067 |
| gemini-3.1-flash-lite, pinned, 60 calls | roof-deck / seismic | 0.067 / 0.000 |
| gemini-3.1-flash-lite, pinned, 60 calls (2026-11-29) | division-26-specifications / cooling-water-flush-plan / heat-rejection-life-cycle-cost | 0.000 / 0.000 / 0.000 |

**Noise.** The baseline on `roof-deck-design` gave 0.110 and 0.029 on two runs with identical settings. Any effect smaller than about 0.08 on a single task is therefore indistinguishable from noise here. I first read the planner cap as harmful (0.043 vs 0.110) and withdrew that claim after the repeat run.

**Efficiency.** Raising the call budget from 30 to 240 raised input tokens from 0.5 M to 3.9 M per run without a consistent score gain (the 30-call run scored 0 because 26 of its 28 tool calls went to the planner). **Figure 2 (score vs cost)** is `figures/fig2_score_vs_cost.png` (29 runs). **Figure 3 (failure breakdown)** is `figures/fig3_failure_breakdown.png` (29 runs, 6 tasks).

## Cross-model comparison: incomplete

I tried pinned single-model runs on two tasks for four more models; only `gemini-3.1-flash-lite` gave valid runs. `gemini-3.8-flash`, `3.6-flash` and `3.5-flash` hit their free daily quota within the first calls, and `gemma-4-26b-a4b-it` returned 429/503 on almost every request. I marked those runs invalid and excluded them from every figure. **The comparison therefore has one valid model, so it is not a cross-model result.**

## Failure analysis

I classified all 29 valid runs (6 tasks) from the grader's `metrics.json` (`scripts/failure-breakdown.py`, output in `failure-breakdown.csv`). **Figure 3** shows the result. Task text and grader check names are not reproduced here, per the dataset terms.

1. **No run passed any hard-requirement set.** `hard_pass_rate` was 0.00 in all 27 runs that report it. Scores run from 0.000 to 0.110 (median 0.029, 12 runs at zero), and every non-zero score is partial credit.
2. **10 of 29 runs (34%) produced no gradable deliverable.** Causes: a required file never written, required fields missing, empty required sheets, an unparseable `.docx`, no output within the call budget, and four runs graded invalid with no reason given. These are completeness failures, not engineering-judgment failures.
3. **The 19 runs that parsed all failed the hard requirements.** In the early `roof-deck-design` runs, installed cost ranged from 0.94 to 1.23 times the certified cost bound, so most designs were both non-compliant and over the bound.
4. **This explains the noise.** The baseline's 0.110 and its repeat's 0.029 on `roof-deck-design` both parsed, but differed in partial credit (0.27 vs 0.07) and in the share of hard requirements registered (0.33 vs 0.04). Scores swing with how many requirements the agent happened to find, and with whether it wrote a complete deliverable at all.

**Newer tasks.** gemini-3.1-flash-lite scored 0.000 on first try on `division-26-specifications`, `cooling-water-flush-plan` and `heat-rejection-life-cycle-cost`, using the whole 60-call budget. In `division-26-specifications` the grader could not parse 4 of 6 `.docx` files and the planner used 57 of 59 calls. Repeats with a check that did nothing scored 0.000 to 0.058, another measure of the noise. Each run also has a second, smaller score file (`reward.delivered.txt`, for example 0.004 against 0.048); I report `reward.txt` throughout and do not know what the other measures.

**Pre-finish check: built and validated offline, not shown to help.** A script (no model call) opens every file in the task's `output/` folder and gives the worker one repair round if a file is empty, unreadable or missing (`PREFINISH_CHECK=1`). Run on eight real past submissions it matched the grader where I could compare: it flags the four `.docx` files the grader could not parse in `division-26-specifications` and the empty worksheets in a zero-scoring `heat-rejection-life-cycle-cost` run, and it passes the others. A first live test with a path bug is excluded. In the corrected live tests it ran on five runs (five tasks), found no problem in any, and so never triggered a repair; the scores were 0.000, 0.000, 0.033, 0.029 and 0.059 (a sixth run hit the daily quota and is excluded). In the later register-step roof-deck run, where the check was off, the grader scored 0 because two `.xlsx` files were plain CSV text; the check, run offline on that zip, flags both, the first live case of the failure it targets. So the check has no measured effect, and a repaired run would still start from partial credit of roughly 0.0 to 0.1.

### One trajectory against an engineer's workflow: `roof-deck-design`, best run (0.110)

The task asks for a roof-deck design (gage, fastener pattern and sidelap connectors by zone), a diaphragm analysis, a requirements register and a design narrative. A licensed engineer would (1) read the project documents and settle which govern where they conflict, (2) fix the design basis (snow with drifts, wind, seismic), (3) divide the roof into zones from the demands in each load scenario, (4) analyse the diaphragm with the deck's own stiffness and check chords and collectors, (5) iterate on cost, and (6) register the clauses applied. The agent's run, read from its log:

- **Reading (about 40 actions).** It listed the files and wrote small scripts to read the spreadsheets, PDFs, drawings and 3D model, discovering by trial which libraries were installed.
- **Early placeholder.** As the task instructs, its first script wrote a safety-net deliverable with a single zone of round-number placeholders. Nothing in the log shows they were later replaced row by row.
- **A real catch.** A script quotes a clause saying the suspended mechanical allowance cannot count as resisting dead load, and removes it. The agent reads clauses closely when it uses code to do so.
- **A vacuous check.** Its "zoning check" held only comments restating the rules, then `print("Zoning rules verified.")`. Nothing was computed, so it could not fail: the clearest stubbed behaviour I found, and what a verifier should catch.
- **Final design.** Three zones in nine rectangles, two gages, three fastener patterns. The final message claims a semi-rigid diaphragm with deflection under a limit; the log does not show these computed rather than asserted.
- **Outcome.** Installed cost was 1.23 times the certified bound and the design was not feasible in every scenario. It satisfied 11 of 21 hard-requirement families and registered 5 of them.

**What separates the scores.** Across the seven parsed `roof-deck-design` runs, the reward tracks how many hard requirements the agent registered in its constraint register more than how many its design satisfied. The best run satisfied 11 hard families and registered 5 (0.110). Another run satisfied the same 11 but registered only 1 (0.038). A third satisfied 11 and registered 1 but scored 0.067, with more of the soft families met. So documentation of the clauses applied is worth as much as the engineering itself, and the agents spend almost no effort on it. I tested a register step (`REGISTER_STEP=1`): the planner and worker stop 15 calls early and a last round rebuilds the register from the project documents, with the total still 60 calls. On flash-lite it showed no benefit. `register_recall_hard` stayed 0.00 on `division-26-specifications` (17 hard requirements missing). `roof-deck-design` was unscorable, and `seismic-diaphragm-shear` scored 0.071 against 0.000 and 0.059 earlier, within noise. In the roof-deck run the model wrote a short hard-coded list instead of extracting the clauses as asked, so a weak model may simply not follow the step. With both steps on, a single `roof-deck-design` run parsed, passed the check and scored 0.029, with `register_recall_hard` 0.074 against 0.037 in the matching run without the step: one run, not evidence.

## Limitations

- Six of 29 dev tasks, mostly single runs, one valid model: this is an engineering log, not a benchmark.
- Free-tier models differ from the Stage 2 model; the failover pool and call budget are workarounds for a constraint the Stage 2 run will not have, and the harness may need a larger budget there.
- Free-tier overload (503), quota limits and WSL shutdowns caused most lost runs, not harness bugs.

## Reproducing

`submission.yaml` and `serve.py` are in the repo root. `analysis/` holds the drivers (`scripts/`), `ablations.csv` (every run, invalid ones prefixed `INVALID-`), `failure-breakdown.csv` and the figures. The dev artifacts come from earlier versions of the harness, so `kit` warns that the manifest does not match this commit. Task files are not included, per the dataset terms.
