<p align="center"><a href="https://huggingface.co/spaces/xli431/EgoOddball"><img src="docs/mark.svg" width="76" alt="Open EgoOddball on Hugging Face"></a></p>

# EgoOddball — Evaluation & Data Quality for Robot Learning

**See beyond the clock.** · [What is EgoOddball?](https://xli431.github.io/egooddball-benchmark/articles/what-is-egooddball.html) · [Articles](https://xli431.github.io/egooddball-benchmark/articles/)

A shared evaluation and delivery inspection toolkit for egocentric data providers and buyers. Measure interaction visibility, compare data quality, and verify deliveries against agreed requirements.

Compare robot failure monitors against a sensor-free timer. Use the same review criteria across a delivery.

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
