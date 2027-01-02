# EgoOddball release status

[Website](https://xli431.github.io/egooddball-benchmark/) · [Hugging Face Space](https://huggingface.co/spaces/xli431/EgoOddball) · [Paper](https://arxiv.org/abs/2611.38981) · [GitHub](https://github.com/xli431/egooddball-benchmark)

[Unified workspace](https://xli431.github.io/egooddball-benchmark/#bench) · Website v1.2 opens with the grasp replay, alarm comparison and direct actions. More contains secondary checks. Website v1.1 lets you send a snapshot from Video QC to Visibility or Suppliers in one tab. The workspace uses a pinned copy of the [public Space](https://huggingface.co/spaces/xli431/EgoOddball/commit/30ad0da7ac34cd4ad623ee2eb6b8986ba2bbada8). The standalone Space stays separate. Changes in either tab do not synchronize. Send again after edits and remove any previous copy from your comparison first. Use Reset all to discard all in-tab data. The CSV, LeRobot and score submission forms share one output area. Export before switching between those input modes.

Website v1.0 introduced the five-task report preview, workflow navigation and [three-minute walkthrough](first-run.md). Website, toolkit, review features and paper follow separate version histories.

| Component | Availability | Evidence and limits |
| --- | --- | --- |
| Audit Kit 0.4.0 | [PyPI](https://pypi.org/project/egooddball/0.4.0/) and source checkout | Offline LeRobot audit. Measured lengths and score logs determine which comparisons are available. |
| [EO-replay-1](replay/index.html) | Offline package and two Hub datasets | Author replay only. Separate from paper results and EO1 review. |
| Paper v2 | [Published estimates](https://arxiv.org/html/2611.38981v2#S5.T2) | Five exploratory FIPER comparisons. The web preview uses rounded Table 2 values. See the paper for uncertainty. |
| Example reports | [Synthetic replay](https://xli431.github.io/egooddball-benchmark/synthetic.html) | Demonstrate the software with invented data. [Reproduction commands](../README.md#reproduce-the-synthetic-benchmark). |
| Verified leaderboard | [Public ledger](https://xli431.github.io/egooddball-benchmark/verified.html) | Requires independent score replay and maintainer review. See [review scope](review.md). |
| Visual Data Quality 0.6 | Space | Sampled video checks support triage. Short problems can be missed. |
| Interaction Quality 0.7 | Space | Human visibility review. Optional detector candidates require a local script. |
| [Contact visibility report](https://xli431.github.io/egooddball-benchmark/coverage.html) | Website · Local processing | Summarizes visual-0.7 review intervals. Repeated clip hashes block aggregation. Different camera views add recording time even when simultaneous. Exported JSON omits filenames. Printed reports may include them. |
| [Dataset value and suppliers](https://xli431.github.io/egooddball-benchmark/value.html) | Public preview | Costs use manual visibility labels only. Compare similar review scopes in one currency. |
| Task-Relevant Data Quality 0.8 | [Review tools](../review-kit/README.md) available, pilot data private | Paired labels and detector checks supported. Overlap and target gaps are experimental proxies. Independent human validation pending. |

Use authorized recordings only. Keep private media and reports out of public issues. A duration difference alone cannot demonstrate visual reliance, timely warning or intervention benefit.
