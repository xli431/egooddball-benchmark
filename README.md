<p align="center"><a href="https://huggingface.co/spaces/xli431/EgoOddball"><img src="docs/mark.svg" width="76" alt="Open EgoOddball on Hugging Face"></a></p>

# EgoOddball Benchmark

**Can your robot failure monitor beat a clock?**

[Watch the 60-second demo](https://github.com/xli431/egooddball-benchmark/releases/download/v0.4.0/EgoOddball-60s.mp4) · [PyPI](https://pypi.org/project/egooddball/) · [Download wheel](https://github.com/xli431/egooddball-benchmark/releases/tag/v0.4.0) · [Run the benchmark](https://xli431.github.io/egooddball-benchmark/replay/) · [Hugging Face collection](https://huggingface.co/collections/xli431/egooddball-benchmark-start-here) · [Colab](https://colab.research.google.com/github/xli431/egooddball-benchmark/blob/main/examples/Replay.ipynb) · [Protocols](protocols/) · [Paper](https://arxiv.org/abs/2611.38981)

A timer scored **0.908 AUROC** on 640 held-out ACT PushT simulations, yet **never raised an alarm** at its calibrated operating point. Restricting observation to the first 50 steps brought AUROC to 0.500. Inspect the recorded episodes and try another monitor.

~~~sh
python -m pip install egooddball
egooddball benchmark --suite pusht --output pusht-report
egooddball benchmark --suite ur3 --output ur3-report
~~~

For the exact published replay, pin `egooddball==0.4.0`. Run locally on CPU with Python 3.9+ or, from a repository checkout, use `docker build -t eo-audit .` followed by `docker run --rm --network none eo-audit`. The benchmark checks bundled CSV digests, replays scores and writes JSON, CSV, [SVG](docs/replay/metrics.svg) and LaTeX to a new folder. No simulator or GPU required for score replay.

| Evidence | What you can reproduce | Scope |
| --- | --- | --- |
| [PushT](https://huggingface.co/datasets/xli431/EgoOddball-PushT-Rollouts) | Clock, command gap and low motion on 256 pilot and 1,024 follow-up simulations | One ACT checkpoint, two disjoint cohorts. No event onset labels. |
| [UR3](https://huggingface.co/datasets/xli431/EgoOddball-UR3-FailureScores) | Three sensor variants per target across 36 held-out cycles | Current faults, two targets. [Data attribution](egooddball/assets/NOTICE.md). |
| [Policy comparison](egooddball/assets/paired.csv) | 32 matched ACT and Diffusion Policy outcomes | Archived, not a detector comparison. |

**Read results by evidence level.** [Paper estimates](https://xli431.github.io/egooddball-benchmark/#results) · [Author replays](https://xli431.github.io/egooddball-benchmark/replay/) · [Independent reviews](https://xli431.github.io/egooddball-benchmark/verified.html). Author replays are separate from independent submissions.

### Research tracks

[Compare your own scores and check entry criteria](protocols/tracks.md) · [CSV adapter](protocols/score_pusht.py)

| Track | Current scope | Evidence still needed |
|---|---|---|
| T1 Time bias | Recorded PushT timer and two online signals | More policies and independently reproduced scores |
| T2 Early warning | Fixed prefixes and alarm replay | Independently annotated onset and last useful intervention time |
| T3 Generalization | Disjoint reset seeds only | Frozen unseen tasks, policies and sites |
| T4 Sensor reliability | UR3 telemetry variants | Paired sensor corruption and shared-failure controls |
| T5 Intervention value | Protocol proposal only | Paired recovery trials with matched false-stop budgets and deadlines |

### Compatibility

ACT generated the released simulation traces. Diffusion Policy contributes archived outcomes. FIPER and Sentinel are supported as score profiles with specified rules. SAFE, OpenVLA, π₀, GR00T and SmolVLA need compatible recorded scores and original-method validation before leaderboard claims. [Connect a new method](protocols/#submit-your-own-monitor).

## Data quality workspace

Review delivery metadata and interaction visibility separately from failure detection.

[Review hand–object visibility](https://xli431.github.io/egooddball-benchmark/#visual) → [Check agreed delivery rules](https://xli431.github.io/egooddball-benchmark/#batch) → [Compare cost per visible hour](https://xli431.github.io/egooddball-benchmark/#suppliers)

**[Open the all-in-one workspace →](https://xli431.github.io/egooddball-benchmark/)**

Choose **Try Video QC** on the overview, rate a second and select **Price this batch**. The visible time updates as you review. Send a fresh snapshot after edits. All processing stays in your tab. Export before reloading. [Monitor audit](https://xli431.github.io/egooddball-benchmark/#csv) · [Compare suppliers](https://xli431.github.io/egooddball-benchmark/#suppliers)

[![Try EgoOddball on Hugging Face](https://img.shields.io/badge/Hugging%20Face-Open%20interactive%20Space-6838CA?style=for-the-badge&logo=huggingface)](https://huggingface.co/spaces/xli431/EgoOddball)

[Website](https://xli431.github.io/egooddball-benchmark/) · [Three-minute guide](docs/first-run.md) · [Paper on arXiv](https://arxiv.org/abs/2611.38981) · [Release status](docs/status.md)

On PushT, a sensor-free clock scored **0.971** balanced accuracy versus **0.712** for FIPER. Time-weighted accuracy changed the comparison to **0.525** versus **0.554**. [Explore five published tasks](https://xli431.github.io/egooddball-benchmark/#results) · [Source, Table 2](https://arxiv.org/html/2611.38981v2#S5.T2)

| Your goal | Start here |
| --- | --- |
| Audit a failure monitor in your browser | [Run the interactive Space](https://huggingface.co/spaces/xli431/EgoOddball) |
| Compare failure monitors on the same rollouts | [Multi-model comparison](docs/benchmark.md) · [Synthetic ranking report](https://xli431.github.io/egooddball-benchmark/synthetic.html) |
| Add a check after LeRobot policy evaluation | [LeRobot integration](docs/lerobot.md) · [Input formats](docs/posteval.md) |
| Review egocentric video quality and delivery metadata | [Video QC and batch checks on Hugging Face](https://huggingface.co/spaces/xli431/EgoOddball) |
| Summarize reviewed contact time across clips | [Local visibility report and synthetic demo](https://xli431.github.io/egooddball-benchmark/coverage.html) |
| Compare suppliers and review automatic flags | [Dataset value report](https://xli431.github.io/egooddball-benchmark/value.html) · [Independent review kit](review-kit/README.md) |
| Submit a method for independent replay | [Leaderboard](https://xli431.github.io/egooddball-benchmark/verified.html) · [Submit](https://github.com/xli431/egooddball-benchmark/issues/new?template=monitor.yml) · [Review process](docs/review.md) |

The Audit Kit evaluates recorded runs offline. Published estimates, synthetic walkthroughs and independently verified entries are separate. Video review supports human judgment. It cannot certify training value.

## Run your first audit

[Preview the synthetic report](https://xli431.github.io/egooddball-benchmark/first-run/audit_report.html) · [First-run guide](docs/first-run.md)

Install from this checkout and run the offline example. No robot, GPU or Hugging Face account required.

~~~sh
python3 -m pip install .
egooddball demo
~~~

## After lerobot-eval

~~~sh
lerobot-eval --policy.path="$POLICY" --env.type="$ENV_TYPE" --output_dir=run
egooddball audit run
~~~

Use your configured simulation flags. The audit finds eval_info.json, lengths.csv and scores.csv or updates.csv in the run directory. Measured lengths enable a duration audit. Monitor comparisons require score arrivals and explicit calibration splits. Without measured lengths the basic audit writes a template. See [optional simulation capture and automation](docs/first-run.md) and [input formats](docs/posteval.md).

Try both monitor comparison and figure export on a synthetic evaluation with egooddball audit examples/posteval. Open the HTML path printed by the CLI. Keep the adjacent SVG figures, JSON and LaTeX table together.

## Reproduce the [synthetic benchmark](https://xli431.github.io/egooddball-benchmark/synthetic.html)

From this checkout with Python 3.9+ and a fresh output directory, run

```sh
python3 examples/benchmark/generate.py
python3 -m egooddball lerobot --input examples/lerobot \
  --outcomes examples/lerobot/outcomes.csv --scores examples/benchmark/scores.csv \
  --profiles examples/benchmark/profiles.json --output replay --draws 1000 --seed 42
diff docs/benchmark.json replay/benchmark.json
diff docs/ranking.svg replay/ranking.svg
diff docs/synthetic.html replay/index.html
```

Open replay/index.html. Timer ranks first on raw balanced accuracy and ties for second on margin over the clock. At the last landmark the tool abstains because no successes remain. The JSON includes thresholds, split sizes, rank intervals, A3 choices and input digests. Use CPython 3.9.13 for the reference build.

## Audit your own LeRobot evaluation

1. Run `python3 -m egooddball lerobot --input ROOT --output inventory`. For Parquet, first run `python3 -m pip install '.[parquet]'`.
2. Complete inventory/outcomes.csv with verified outcomes and splits. Export [timestamped scores](docs/lerobot.md) on a common grid and adapt [the profiles](examples/benchmark/profiles.json) before opening TEST results.
3. Run the comparison command above with your local paths and a new output directory. Keep your report private until you review task names and metadata. For one monitor or lengths alone, omit the profiles option. See [formats](docs/toolkit.md) and [RoboMIND local import](docs/robomind.md).

Run `python3 -m unittest discover -s tests` for verification. Install `'.[parquet,robomind]'` for optional format tests. No GPU or robot connection is required.

Apache-2.0 covers this toolkit and its synthetic examples. Third-party datasets, publications and detector implementations retain their own terms. Cite the paper using [CITATION.cff](CITATION.cff).
