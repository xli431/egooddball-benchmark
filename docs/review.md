# Verified score replay · EO1

[Leaderboard](https://xli431.github.io/egooddball-benchmark/verified.html) · [Submit](https://github.com/xli431/egooddball-benchmark/issues/new?template=monitor.yml) · [Preview locally](https://huggingface.co/spaces/xli431/EgoOddball)

The public unit is a **replayed score stream on one fixed task**. A badge attests to a reproduced audit of recorded predictions and a documented protocol check. It gives no guarantee of independent model training, visual reliance, pre-onset warning, intervention benefit or safety. Positive margins are not required. Authors cannot approve their own entries.

## 1 · Contributor

Use a clean checkout of this public repository. Record the full commit and Python version. The reference environment is CPython 3.9.13. Only use public artifacts you may share. Pin the evaluator, data revision, participant split, exclusions, decision unit, timing, reference and grid before measuring the candidate. Never infer lengths from video or the final alarm. Collect predictions causally before revealing future updates. Disclose previous TEST use. Reject contaminated, censored or synthetic submissions.

Place exactly these four plain files in a new directory. See the [synthetic example](../examples/review) and [LeRobot format](posteval.md). File limit is 10 MB each. Use UTF-8, one task, explicit CAL and TEST, optional DEV and exact episode seeds. Enter a blank seed only if missing from the evaluation. Keep files and line endings unchanged during replay.

| File | Contents |
|---|---|
| eval_info.json | LeRobot per-task per-episode boolean outcomes |
| lengths.csv | task_group,task_id,episode_ix,seed,length,split |
| reference.csv | task_group,task_id,episode_ix,seed,observed_step,available_step,score_reference |
| candidate.csv | The same six keys followed by score_candidate |

Scores must be finite and higher for risk. Steps are zero-based. Match actual arrivals exactly. Do not backdate delayed scores. Late arrivals at or beyond termination get no credit. Use separate boards for different schedules. The Space can generate the candidate template. Its local receipt is separate from EO1.

Run from the repository root with a fresh output path.

~~~sh
python3 -m egooddball.review examples/review --demo --out demo.json
python3 -m egooddball.review /path/to/files --out report.json
~~~

The first command is a synthetic smoke test only. The second prints one EO1 line binding all four file hashes, scoring modules and canonical results. Paste it unchanged in a [new monitor issue](https://github.com/xli431/egooddball-benchmark/issues/new?template=monitor.yml). Keep the title prefix and add the method and version. Include a permanent public artifact URL with all four inputs and the exact source commit. Use one issue per release. Review all public files for identifiers and rights. Never include secrets, local paths, private datasets or participant footage.

## 2 · Independent reviewer

Use a separate account and machine or clean environment. Disclose conflicts and decline work on your own methods, collaborations or data. Only run the trusted benchmark checkout. Treat submissions as inert data. Never run contributor scripts. Check artifact licenses and hashes, splits, exclusions, data origin, independence, label semantics, timing, training and selection provenance against the frozen protocol. Recompute from the four original files and compare the exact EO1 line. A discrepancy or unclear provenance stays unverified. Report the reason on the issue.

Run the following from the trusted checkout with GitHub CLI read access to bind the current issue text.

~~~sh
python3 -m egooddball.admit 123
~~~

Replace 123 with the issue number. For a pass, publish the unmodified canonical report.json from your own run in a public GitHub repository at a fixed commit. In a separate comment document the environment, conflicts and checks. Then post a plain three-line issue comment with these placeholders replaced, without Markdown fences.

~~~text
REPLAY EO1 <64-hex replay digest>
PROTOCOL PASS <64-hex issue snapshot>
EVIDENCE https://github.com/OWNER/REPO/blob/FULL_40_HEX_COMMIT/report.json
~~~

A changed issue requires fresh review. Matching files alone cannot establish reviewer independence or evidence quality.

## 3 · Maintainer

Only the repository owner can build an admission through this command. Verify the two other accounts belong to distinct, independent people, inspect provenance and the review note, confirm the data are real, and retrieve the original files separately. The owner cannot enter their own methods under this policy. Use the numeric ID after issuecomment- from the review permalink.

~~~sh
python3 -m egooddball.admit 123 --review 456 --directory /path/to/files --checked-provenance-and-independence
python3 -m unittest discover -s tests
git diff -- docs/verified.json
~~~

The command reruns EO1, checks GitHub identities, issue and review binding, checks the pinned public reviewer report, rejects duplicates and stages a local ledger change for inspection. Review the diff, commit only the approved ledger change to the official repository and confirm the Pages build. Close the issue with the published link. Never accept direct ledger edits from contributors. No untrusted workflow has write access through this process.

The ledger is maintainer-curated. Its version history records admissions. If evidence is disputed, open a linked issue, temporarily remove the entry in a documented commit and require a new review before reinstatement. Changes to evidence after publication are not monitored automatically.

## Scoring contract

EO1 uses per-stream maxima over successful CAL episodes, the higher 95th percentile and strict exceedance. The clock uses the same observation and arrival schedule. Require at least five CAL successes and five TEST outcomes per class. Landmark support is at least five per class among survivors with length greater than the landmark. Only earlier arrivals count. Unsupported cells are absent from the ranking. DEV does not determine scores. Use 2,000 outcome-stratified paired bootstrap draws, seed 42, fixed calibration. The primary quantity is candidate minus clock full balanced accuracy. Ties within 1e-12 share rank. Grouping fixes protocol, scoring code, episode export, lengths and reference bytes including grid. Even different serialization can split boards. Native detector profiles have distinct calibration and require separate reporting.
