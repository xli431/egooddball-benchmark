# Multi-model comparison for robot failure monitors

**Audit Kit · Monitor comparison 0.3** · [Example rankings](https://xli431.github.io/egooddball-benchmark/synthetic.html) · [Hugging Face Space](https://huggingface.co/spaces/xli431/EgoOddball)

Compare recorded scores from several failure monitors on the same robot rollouts. A monitor can use vision alone or combine multiple inputs, such as video and robot state. The audit reads the resulting scores and their arrival times. Testing whether a multimodal monitor relies on a particular input requires a separate ablation.

Use `--profiles examples/benchmark/profiles.json` with the LeRobot or flat audit command. Use at least two named profiles. Each has a primary setting and named alternatives. Fix the streams, settings, primary, sampling grid, landmarks and seed before evaluation. Compare one task at a time. All streams must share observation and availability times. Do not forward-fill missing detector calls. For unmatched grids use separate reports.

## Score replay

Only successful CAL episodes fit thresholds. Each setting specifies a score column, rule and linear quantile q in (0,1). All streams increase with failure risk. Each rule also runs a sensor-free clock with the same update and result times. Alarms start at the first qualifying arrival.

| Profile | Calibration and aggregation | Alarm | Clock input |
|---|---|---|---|
| fiper_ct | Quantile of episode maxima after rolling sum | ratio > 1 | step + 1 |
| fiper_tvt | Per-step quantile over active CAL trajectories, mean threshold beyond CAL support | ratio > 1 | step + 1 |
| sentinel_t_iid | Quantile over pooled updates | score ≥ threshold | zero-based observed step |
| sentinel_ep_iid_cum | Quantile of episode maxima of already cumulative exports | score ≥ threshold | zero-based observed step |

FIPER-style profiles require immediate dense nonnegative updates. Add 0.000001 before summing the last window updates (default 1, or "all" for the entire prefix). Sentinel-style profiles consume exported values directly. These are explicit calibration and alarm variants. Verify parity with your exact detector release before claiming native reproduction. No detector training, model inference or SAFE-specific calibration is included.

## Interpretation

- The [reference audit](toolkit.md) defines the hindsight length ceiling, balanced accuracy, TWA and landmark risk set. Profiles override its default calibration and selection rules. The maximum TEST length fixes the TWA time scale across folds.
- The chart compares primary full-rollout bAcc ranks with ranks by monitor bAcc minus its matched clock bAcc. Ties use midranks after rounding to 14 decimal places. The gap is descriptive. It does not isolate visual evidence. Landmark tables change the population as well as the observation window.
- Within each eligible population resample TEST episodes with replacement separately by outcome, retaining pairings across all methods and clocks. Report 2.5% and 97.5% percentile ranges, fractional first-place shares, frequency of disjoint leader sets and Kendall tau-b over defined draws. Require at least five of each outcome for intervals and positive landmarks with five of each for landmark estimates. Training, CAL and primary choices stay fixed. Correlated episodes need a separate cluster design. No multiplicity correction or winner test.
- A3 estimates sensitivity to setting reuse separately for each profile and its clock. Within each outcome sort TEST by SHA-256 of seed|task|episode-ID and alternate folds starting at 0. Select maximum balanced TWA on the opposite fold with lexicographic setting ties. Average the two held-fold values equally. Subtract the same fold average using a single setting chosen on all TEST (an intentionally optimistic comparator). Minimum two episodes per class and H > 1. This diagnostic does not alter the primary ranking or deliver an independent confirmation. DEV is ignored in profile mode.
- Report eligibility failures. Keep input hashes, plan and software commit. Randomness is seeded. The public example uses fictional score columns on a tiny fixture. Neither lead time before onset nor intervention utility follows from this exercise.
