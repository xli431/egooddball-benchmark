# EO-replay-1 · data credit and scope

**ur3.csv** · Derived from M. Tyrovolas, K. Aliev, D. Antonelli and C. Stylios, UR3 CobotOps (2024), UCI Machine Learning Repository, https://doi.org/10.24432/C5J891. CC BY 4.0 https://creativecommons.org/licenses/by/4.0/ . Changes: selected the 36 test cycles, removed missing labels after cycle-local feature extraction, replaced raw telemetry and timestamps by row offsets, frozen predictions and flags. Credit https://huggingface.co/xli431/CoreSense-UR3Monitor for the six classifiers. This dataset retains CC BY 4.0 attribution.

**pusht.csv and replication.csv** · Newly collected simulation summaries using gym-pusht 0.1.8 and https://huggingface.co/aadarshram/act_pusht at 6d403b142934aaef61fc07f5eec1515c4325751f. Outcomes, lengths and quantized per-call monitor inputs only. These files omit camera frames, model parameters and training demonstrations.

**paired.csv** · Separate archival paired outcome replay. Same ACT checkpoint versus https://huggingface.co/lerobot/diffusion_pusht at 046fc281b07dcb97b191aaf3d48b457347f3dabe. Seeds 89200–89231. Initial observation digests matched across both policies. No new diffusion inference was performed. Different training histories, open-loop lengths (10 vs 8), and one diffusion sampling stream (1169, 100 DDPM steps) limit attribution.

Code follows the repository license. Model and source dataset terms remain with their respective authors. All tables are descriptive author results. No evidence of pre-onset warning or intervention benefit is claimed.
