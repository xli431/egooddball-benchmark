# EgoOddball Audit Toolkit 0.3

For profile mode and cross-fitted A3 see the [benchmark guide](benchmark.md). The rules below describe default mode.

For local LeRobot datasets see the [adapter guide](lerobot.md).

Use recorded outcomes and score arrivals to check how much discrimination a monitor achieves compared with elapsed time. Compute each task separately. This tool never sends robot commands.

## Start with outcomes

CSV, JSONL and Parquet use the same column names. Minimal synthetic CSV:

```csv
id,task,length,failure
a,pick,4,0
b,pick,8,1
```

Run `python3 -m egooddball audit --input lengths.csv --output lengths-report --synthetic`.
The ceiling is 1.0 here. It is the maximum TEST balanced accuracy of a single fixed alarm step chosen in hindsight. A high ceiling indicates opportunity for bias. It cannot identify which cues an actual model uses. With only one outcome, this value is null.

For Parquet install `python3 -m pip install '.[parquet]'`. Use a new destination each time. Mark all artificial logs with `--synthetic`. The bundled demo and JSON with synthetic=true are automatically marked. No telemetry or remote service. Episode IDs are omitted from reports. Task and score column names are displayed, so sanitize them before sharing.

## Add a monitor

Use the [complete example](../egooddball/demo.csv). Each row contains one score update. CSV headers:

```csv
id,task,split,length,failure,observed_step,available_step,score
```

| Field | Meaning |
| --- | --- |
| id | Globally unique string per rollout. All its rows must agree on metadata. Distinct observation steps only. |
| task | Task name. Use separate runs for distinct termination policies or incompatible time grids. |
| split | CAL fits thresholds on successes. Optional DEV selects among candidate streams. TEST supplies reported metrics. Required for score logs. Metadata-only rows default to TEST. |
| length | Number of steps in the raw rollout, including its final zero-based step. Last observed index 84 means length 85. Never substitute the number of sparse queries. |
| failure | Integer 1 for failure or 0 for success. Define the predicate and handle censored outcomes before exporting. |
| observed_step | Nonnegative observation index strictly below length. |
| available_step | First decision step where the computed score is available. At least observed_step. Arrivals at or after length are counted as late and cannot alarm. |
| score | Finite risk value, higher means more risk. For multiple candidates use columns like score_a and score_b on the same observation and arrival grid. |

Each scored episode needs at least one row. A TEST episode with only late arrivals remains in the denominator with no alarm. A CAL success without any usable score blocks the audit. Compare missing IDs with your rollout manifest before importing. A missing episode cannot be detected from the score file alone. Never fill missing observations with future data. Delayed measurements require a common time base.

JSONL uses one row object per line. Nested JSON accepts the [legacy episode schema](../quick_audit/synthetic.json) with a single score. The toolkit takes landmark fractions from the command line, ignoring legacy landmark_step. The CLI reads logs into memory. Run large workloads one task at a time.

## Freeze settings before inspecting TEST

```sh
egooddball audit --input logs.csv --output run-01 \
  --quantile .95 --quantile-method higher --landmarks .25 .5 .75 \
  --draws 1000 --seed 42
```

- **A1.** Each CAL success contributes its maximum usable value. Select the sorted value at zero-based index ceil(q(n−1)), or interpolate with linear. Alarm at the first arrival strictly above threshold. Clock values are observation indices on the same arrival grid. Sparse or informative query timing can itself convey information. These reference rules do not replicate arbitrary detectors.
- **TWA.** For H = maximum TEST length, average success specificity and mean failure credit. Detection at a earns 1−a/(H−1). A miss earns zero. Undefined for H=1 or missing classes. This is an elapsed-step metric, not lead time before onset.
- **A2.** L = floor(fraction × H). Keep length > L and use arrivals < L. No available score means no alarm. Require five of each outcome and L > 0. Missing estimates have reasons. On sparse grids, the clock may differ across episodes even at L. Strict bAcc pair reversals flag ordering changes across populations. Ties are omitted.
- **Selection.** With multiple candidate streams and both DEV outcomes, choose the highest DEV bAcc per task, breaking ties by ascending column name. The same CAL thresholds are used on TEST. Without eligible DEV, no selection is made. All candidates remain visible. This is a separate DEV split, not the paper's two-fold A3 sensitivity analysis.
- **Uncertainty.** Paired percentile intervals for monitor minus clock bAcc resample episode-level credit differences within each outcome in each eligible set. Fewer than five per outcome or zero draws disables intervals. Fixes training, selection, thresholds and risk sets. No adjustment for multiplicity, correlated sessions or configuration clusters. Do not infer significance of rank changes from marginal intervals.

## Fixed-cadence metadata

Only if queries are known to start at zero and repeat every K steps with immediate availability, add `--clock-stride K` to metadata with successful CAL rows. This simulates clock queries through the last available step. It cannot reconstruct a learned monitor.


## Files and verification

- audit_summary.json stores input SHA-256, settings, thresholds, counts, metrics and reversals. Retain it alongside the immutable input and software revision.
- audit_report.html is self-contained and works offline.
- paper_table.tex provides a tabular fragment for inclusion in a LaTeX document. Use a Unicode engine for non-ASCII labels.

