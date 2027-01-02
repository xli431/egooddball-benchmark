# Replaying and extending EgoOddball

The standard-library command reads the four CSVs in egooddball/assets and checks their SHA-256 identities. It does not download a model. Read [the attribution notice](../egooddball/assets/NOTICE.md) and the [pilot](pusht.md) and [replication](replication.md) plans before interpreting results. These are author diagnostics. New benchmark inputs and software have separate versions.

[Try a recorded monitor and read the five track definitions](tracks.md)

## Optional ACT collection

Use Python 3.11 in a dedicated environment. From this directory, install the pinned simulation stack. Download the upstream source wheel rather than running a checkpoint's repository code. The adapter checks the extracted ACT source and each weight file before loading. Upstream ACT is by Tony Z. Zhao and the Hugging Face team, Apache 2.0. The adapter uses the model classes with local configuration, zero latent in eval mode, stored normalizers, CPU and two torch threads.

~~~sh
python -m pip install -r requirements-act.txt
python -m pip download --no-deps lerobot==0.4.3
unzip -p lerobot-0.4.3-*.whl lerobot/policies/act/modeling_act.py > upstream.txt
mkdir -p act
while read -r hash file; do
  curl --fail --location "https://huggingface.co/aadarshram/act_pusht/resolve/6d403b142934aaef61fc07f5eec1515c4325751f/$file" -o "$file" || exit 1
done < act.sha256
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
python collect_act.py pilot-new.csv
python collect_replication.py replication-new.csv
~~~

The release tables are frozen. Compare regenerated outputs separately. Physics, floating-point arithmetic and platform differences can change a trajectory. The archived 32-policy-pair table is a separate descriptive comparison. Raw demonstration data and weights are excluded.

## Optional UR3 regeneration

Use an ordered CSV export of the original [UCI workbook](https://doi.org/10.24432/C5J891), retaining its column names, blank labels and row order. Use NumPy and the reviewed [CoreSense-UR3Monitor](https://huggingface.co/xli431/CoreSense-UR3Monitor) repository including its weights. Run:

~~~sh
python export_ur3.py urdata.csv CoreSense-UR3Monitor ur3-new.csv
~~~

Read the [UR3 data card](https://huggingface.co/datasets/xli431/EgoOddball-UR3-FailureScores) for attribution, feature definitions and label interpretation. Scores are evaluated at the current row. Tied scores receive half ROC credit. AP sums precision at each distinct threshold times its recall increment. Rows in a cycle are correlated.

## Submit your own monitor

1. Use a fresh test set if prior access influenced design. Capture one risk score, observation time and actual availability time on each scheduled call. Keep public episode lengths and outcomes out of online inference.
2. Follow [the four-file contract](../docs/review.md). Audit against the same decision grid. For a custom report, [profiles](../docs/benchmark.md) explain the FIPER and Sentinel rules. Those profiles alone do not execute their original detectors.
3. Run the checker locally. Independent review covers score replay, separately from author results. A new policy or different input schedule needs its own comparison group.

The PushT difference intervals use 2,000 bootstrap draws with seed 42, sampling episodes within outcome classes and retaining method pairing. They condition on calibration. The separate policy-pair interval resamples 32 pairs. Neither procedure accounts for new training runs. Do not infer early warning, causal sensor dependence or hardware safety.
