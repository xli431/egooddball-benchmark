# From a policy evaluation to an exposure audit

For automatic file discovery, run egooddball audit RUN. See [the first-run guide](first-run.md). The explicit form below reads only the files you specify.

Keep your existing LeRobot environment and policy flags. Point EgoOddball at the evaluation output directory containing eval_info.json. No robot, GPU or model calls are made by the audit.

```sh
lerobot-eval --policy.path="$POLICY" --env.type="$ENV_TYPE" --output_dir=run
egooddball audit --input run --lengths run/lengths.csv --output report
```

The first command assumes a configured evaluation environment. Supply your usual environment-specific options. The second uses actual per-episode decision counts from your logger. Standard evaluation summaries may lack them. If you omit --lengths and the export lacks a per-episode length, the command writes a blank lengths.csv template and prints **No metrics computed**. Require audit_summary.json in automation. Fill the template and rerun with a new output path. Never substitute an episode cap, reward, rendered video length, last alarm or batch duration.

## Input contract

The [LeRobot evaluator](https://github.com/huggingface/lerobot/blob/main/src/lerobot/scripts/lerobot_eval.py) produces multiple formats across releases. This adapter supports per_task entries with task_group, integer task_id and metrics.per_episode containing episode_ix, boolean success and optional seed. A measured length on the episode object is also supported. Confirm that false means task failure in your environment. Abort or censor invalid recordings upstream. Aggregates alone are rejected.

Use [one exposure row per episode](../examples/posteval/lengths.csv). Match task_group, task_id, episode_ix and seed across files. Leave seed blank only when absent from the evaluator. Keep one evaluation per input. Record length as a positive count of executed decisions before termination. Declare CAL, optional DEV and TEST assignments before inspecting results. With inline lengths only, all episodes are TEST and only the ceiling is available by default.

For existing monitors add --scores updates.csv with this header and one row per update. Use zero-based episode-local steps. Include the lengths sidecar to declare the splits.

```csv
task_group,task_id,episode_ix,seed,observed_step,available_step,score_state,score_visual
```

All columns must share the same update grid and readiness. Use separate audits for different grids. For [native-style comparisons](benchmark.md), add --profiles with the corresponding names. For v2.1 or v3 dataset metadata use the [dataset adapter](lerobot.md).

## Fixed-horizon latent forecast diagnostic

Run this synthetic example from a checkout after installation.

```sh
egooddball audit --input examples/posteval --lengths examples/posteval/lengths.csv \
  --latent examples/posteval/latent.jsonl --output latent-report
```

[Example traces](../examples/posteval/latent.jsonl) contain predicted and observed vectors in a common frozen representation. The prediction may use only evidence available at source_step. Record when the forecast is ready (prediction_ready), the target index (target_step), when the observed target embedding is ready (target_ready), and the actual score arrival after comparison (available_step). A predicted vector alone is a different signal. Use one fixed positive forecast span and vector dimension per run. The adapter computes mean squared error across dimensions. One unique target per episode and target step is required. Keep a separate missing-target log. Episodes with no updates block the comparison.

The clock observes target_step and arrives alongside the score. If the forecast targets frame 12 and the residual arrives at 14, it cannot trigger before step 14. Scores arriving at or beyond the executed length are late. Keep task time, chunk cadence and forecast span distinct. The adapter can validate ordering but cannot verify that upstream encoders used causal inputs.

To study incremental information, export separate frozen state/action and state/action-plus-residual risk scores on the same grid. Compare on held-out episodes with paired uncertainty and a prespecified operating point. A residual beating a clock does not isolate a visual contribution. Useful warning requires reviewed onset intervals, aligned clocks and false-alarm accounting. This example contains planted signals and does not evaluate JEPA, visual reliance or intervention outcomes.
