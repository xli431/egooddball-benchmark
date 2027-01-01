# Three-minute walkthrough · Your first audit

[View a finished synthetic report](https://xli431.github.io/egooddball-benchmark/first-run/audit_report.html) · [Try the Space](https://huggingface.co/spaces/xli431/EgoOddball)

## 1. See the effect

Start with the [published PushT comparison](https://xli431.github.io/egooddball-benchmark/#results). A timer has more chances to fire on long failures. Compare balanced accuracy with time-weighted accuracy. Neither score on its own shows how early a warning arrived.

## 2. Run a synthetic example

For a browser-only walkthrough, [open Hugging Face](https://huggingface.co/spaces/xli431/EgoOddball) and try the demo. For local work, clone the repository first.

~~~sh
git clone https://github.com/xli431/egooddball-benchmark.git
cd egooddball-benchmark
~~~

The three-minute target assumes an existing Python environment. It has not been timed with external users.

From the root of a clean checkout, install in your evaluation environment. Use Python 3.9+ for offline auditing. The optional simulator entry point needs the dependencies of your own LeRobot installation.

~~~sh
python3 -m pip install .
egooddball demo
egooddball audit examples/posteval
~~~

The first report uses bundled synthetic data. The second exercises LeRobot-format input with two invented monitors. Open the printed HTML path. Read the duration ceiling, then compare the monitors against the matched clock on the full TEST episodes and at supported landmarks. A positive margin alone does not establish vision, early intervention or causal benefit.

## 3. Use your own run

Keep your usual policy and simulation flags. Use a new evaluation directory per run. If you already have a logger recording measured decision counts, the workflow is

~~~sh
lerobot-eval --policy.path="$POLICY" --env.type="$ENV_TYPE" --output_dir=run
egooddball audit run
~~~

Inside the evaluation directory, simply run egooddball audit. The positional form reads these files only from that directory.

| File | Purpose |
|---|---|
| eval_info.json | Per-task episodes with outcomes. Inline measured lengths alone permit a descriptive ceiling. |
| lengths.csv | Actual decision counts and predefined CAL, optional DEV and TEST assignments. Required for monitor comparison. |
| scores.csv or updates.csv | Optional causal score streams on a common grid. Use --scores FILE if both exist. |
| profiles.json | Only used if explicitly supplied with --profiles FILE. Profile runs have their own outputs. |

Review the printed file choices. Do not mix runs. Use the explicit form egooddball audit --input run to disable discovery of companion files. See [the schema](posteval.md) for keys, score direction and timing. Separate runs and score grids require separate audits.

If the export lacks lengths and you have no scores, the CLI writes a lengths.csv template only. Fill it with counts from the logger and predetermined splits, put it beside eval_info.json, then rerun. Do not assume timeout caps, padded frames or last alarm times are durations. Missing data cannot be recovered from aggregate success rates. Never choose a split from observed performance.

### Optional capture for new simulations

For a configured LeRobot simulator with no length logger, the experimental wrapper calls the installed LeRobot evaluator with your existing flags. It runs the policy, unlike the offline audit. It does not set a policy, move physical hardware on its own, send files to EgoOddball, change installed sources or add monitor scores. Use local simulation settings only. Your LeRobot environment and its own network settings still apply.

~~~sh
egooddball-eval --policy.path="$POLICY" --env.type="$ENV_TYPE" --output_dir=run
egooddball audit run --require-metrics
~~~

The adapter wraps rollout and eval_policy for this process only. It counts through the first true done flag per batch row, checks episode order and removes excess final-batch rows. This assumes the [LeRobot evaluator](https://github.com/huggingface/lerobot/blob/main/src/lerobot/scripts/lerobot_eval.py) preserves per_episode records with zero-based episode_ix in batch order and done is a boolean batch-by-time tensor. Validate against your logger before research use. Interface tests use simulated batches. No compatibility guarantee across LeRobot releases. If unsupported, use the explicit measured-length route.

## Automation and artifacts

~~~sh
egooddball audit run --output report --require-metrics
~~~

Choose a fresh explicit output directory in CI. Missing lengths or a missing TEST class returns a nonzero exit with --require-metrics. This checks full balanced accuracy support only. To require monitor results too, verify the pipeline is paired-grid-max-strict in audit_summary.json and inspect each task. The default positional path is run/egooddball-report, then run/egooddball-report-2 and so on. Explicit output paths are never reused.

Keep the report directory together. The HTML links to the JSON, LaTeX table and SVG figures. With scores, inspect full monitor minus clock bAcc with paired 95% intervals and rank changes at supported landmarks. Intervals require five TEST episodes of each outcome and positive bootstrap draws. Landmarks require five per class at risk. A dash means unavailable. The population can change across windows. Figures abbreviate long labels, so check against the table before publication. Cite the protocol, software commit, splits, timing units, seeds and exclusions. Review task names for privacy. Nothing is submitted automatically.

For a public independent review, follow [EO1](review.md) separately. The everyday report and browser preview are not certificates.

## Usability study

Recruit researchers new to the kit. With consent, record three milestones from opening the quickstart on a machine with Python and an evaluation log ready. Ask them to explain why the clock matters, finish one synthetic audit, and locate a usable plot with the right task, uncertainty and support. Record elapsed time, assistance, failures and reasons separately. Keep unsuccessful sessions in the denominator. Targets of 30 seconds, 3 minutes and 10 minutes are goals awaiting user testing. Do not collect inputs or telemetry by default.
