# EgoOddball tracks and entry criteria

The software version and the data version are separate. The [v0.4.0 wheel](https://github.com/xli431/egooddball-benchmark/releases/tag/v0.4.0) reads EO-replay-1. This page describes the current scope and proposals for new data. No overall rank combines the five questions.

## T1 · Can a detector beat elapsed time?

**Available for replay.** Compare identical initial conditions, calls and outcome definitions. Use the [pilot](pusht.md) and [replication](replication.md) separately. Primary diagnostic for the stream adapter is paired balanced accuracy difference from the clock. Include the interval, recall, false alarm rate, alarms, AP and AUROC. Always show the full run and fixed prefix together. A lower false alarm rate alone can reflect a silent detector.

### Try a score stream in a checkout of main

Use the new repository script with the installed package. Run the following in the repository root. The first command exports the command-gap baseline as an example. Replace the final column with a causal score for each scheduled call to compare your own method. Keep larger values for higher risk.

~~~sh
python -m pip install .
python protocols/score_pusht.py --cohort replication --example > gap.csv
python protocols/score_pusht.py --cohort replication --scores gap.csv > gap.json
~~~

The replication file has 15,130 calls. The expected full-run example has 640 tests, 591 positives, 529 misses and balanced accuracy 0.481025. The report contains a score digest. Use the same cohort option for both commands.

| Field | Meaning |
| --- | --- |
| seed | Exact simulator reset key |
| step | Pre-action simulator step, starting at zero |
| available | First usable simulator step. This synchronous diagnostic requires equality with step |
| risk | Finite scalar using information already available at that call |

Do not give the model identifiers, outcomes, lengths, later calls or the complete template. A scoring file can pass structural checks and still contain hindsight. Generate scores online or from strictly bounded prefixes and retain the generating code. If a detector is asynchronous, preserve its true arrival times and use the [general score audit](../docs/benchmark.md) in a separate group. Do not round delays away. The template cannot reconstruct raw images or action distributions.

**Evidence levels.** [Paper estimates](https://xli431.github.io/egooddball-benchmark/#results) retain their original protocol. [Author replays](https://xli431.github.io/egooddball-benchmark/replay/) are new diagnostics. Local comparisons are unverified. To request [independent review](../docs/review.md), provide the four original artifacts on a clean, eligible evaluation. The local comparison above does not confer an EO1 badge.

## T2 · Is an alarm early enough to matter?

**Prefix diagnostic available. Onset evaluation pending.** Collect episode, event type, onset interval, independent adjudication, first available alarm, last useful response time and censoring reason. Freeze the required lead before collection. Count a warning only if it precedes the earliest plausible onset by that lead and meets the response deadline. Report on-time recall at a common clean-episode false-stop budget, ambiguous cases, misses, late alerts and lead-time quantiles among hits. Publish sensitivity to both onset bounds. Preserve all eligible failures in the denominator, including silent cases. PushT termination and UR3 row labels do not establish an onset.

## T3 · Does a frozen detector transfer?

**Fresh resets available. Cross-domain evaluation pending.** Freeze training data, policy revision, detector, score direction and threshold on the source. Hold out entire tasks, policies or sites and identify which axis changed. Report each target's balanced accuracy and clean false-stop rate, worst group and macro average. Separate recalibrated results. Use grouped uncertainty over independent held-out units. The 32 paired policy outcomes compare task completion only.

## T4 · Which sensor evidence is reliable?

**UR3 score replay available. Controlled perturbations pending.** Keep the two targets separate. Report positive and negative counts, AP, misses and false alarms for tool current, all currents and physical multimodal inputs. Rows within one cycle are correlated. Use whole cycles for resampling. For new experiments pair clean signals with specified dropout, delay or shared drift on identical recordings, keep the clean threshold frozen and report the change in misses and false alarms. Treat separately trained models as descriptive comparisons.

## T5 · Was an intervention worthwhile?

**Prospective protocol only.** Start with paired simulation resets. Compare no intervention, clock, reactive rule and candidate with the same action set, information deadlines and permitted recovery budget. Freeze thresholds on separate clean runs. Preserve every timeout and failed recovery. Report paired changes in task success, unnecessary stops on clean runs, recovery cost and elapsed time with paired uncertainty. Identify counterfactual failures using the matched no-intervention arm. A detection result cannot certify recovery or authorize hardware use.
