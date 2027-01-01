# EgoOddball Benchmark

[Verified leaderboard](https://xli431.github.io/egooddball-benchmark/verified.html) · [Submit a monitor](https://github.com/xli431/egooddball-benchmark/issues/new?template=monitor.yml) · [Independent review guide](docs/review.md) · [Interactive Space](https://huggingface.co/spaces/xli431/EgoOddball)

Verified entries require independent score replay and a separate maintainer review. Published estimates and synthetic examples are outside this board.

[Open the benchmark](https://xli431.github.io/egooddball-benchmark/) · [Method](docs/benchmark.md) · [LeRobot guide](docs/lerobot.md) · [Paper](https://arxiv.org/abs/2611.38981)

After policy evaluation, check whether the ranking of failure monitors survives a clock baseline. This offline tool uses recorded outcomes and score arrival times. All bundled trajectories and scores are synthetic. The demo illustrates an evaluation artifact and makes no performance claim about published detectors.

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

## Reproduce the page

From this checkout with Python 3.9+ and a fresh output directory, run

```sh
python3 examples/benchmark/generate.py
python3 -m egooddball lerobot --input examples/lerobot \
  --outcomes examples/lerobot/outcomes.csv --scores examples/benchmark/scores.csv \
  --profiles examples/benchmark/profiles.json --output replay --draws 1000 --seed 42
diff docs/benchmark.json replay/benchmark.json
diff docs/ranking.svg replay/ranking.svg
diff docs/index.html replay/index.html
```

Open replay/index.html. Timer ranks first on raw balanced accuracy and ties for second on margin over the clock. At the last landmark the tool abstains because no successes remain. The JSON includes thresholds, split sizes, rank intervals, A3 choices and input digests. Use CPython 3.9.13 for the reference build.

## Audit your own LeRobot evaluation

1. Run `python3 -m egooddball lerobot --input ROOT --output inventory`. For Parquet, first run `python3 -m pip install '.[parquet]'`.
2. Complete inventory/outcomes.csv with verified outcomes and splits. Export [timestamped scores](docs/lerobot.md) on a common grid and adapt [the profiles](examples/benchmark/profiles.json) before opening TEST results.
3. Run the comparison command above with your local paths and a new output directory. Keep your report private until you review task names and metadata. For one monitor or lengths alone, omit the profiles option. See [formats](docs/toolkit.md) and [RoboMIND local import](docs/robomind.md).

Run `python3 -m unittest discover -s tests` for verification. Install `'.[parquet,robomind]'` for optional format tests. No GPU or robot connection is required.

Apache-2.0 covers this toolkit and its synthetic examples. Third-party datasets, publications and detector implementations retain their own terms. Cite the paper using [CITATION.cff](CITATION.cff).
