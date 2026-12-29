# RoboMIND local metadata workflow

Use the official [dataset card](https://huggingface.co/datasets/x-humanoid-robomind/RoboMIND) to review access and publication terms personally. This tool never logs in, downloads trajectories, opens images or accepts conditions. Keep all inventory, paths, labels and operator identifiers local.

Save a public [revision listing](https://huggingface.co/api/datasets/x-humanoid-robomind/RoboMIND/revision/e7ffe31d1fe983a42c3d7b79d192f554fc05b86e) as catalog.json and run

```sh
python3 -m egooddball.robomind --catalog catalog.json --output inventory
```

The importer counts failure_data trajectory.hdf5 paths. Only 失败放置 (failed placement) is a task-failure candidate, subject to independent outcome verification. Exclude motion quality, contact, retries, displacement, equipment anomalies and unknown categories because they cannot establish final task failure. File counts cannot supply lengths or actual outcomes.

## Authorized local pairs

Install `python3 -m pip install '.[robomind]'`. Copy inventory.csv to pairs.csv. Leave pair empty for unused records. For each independently verified failure keep the original trajectory_id, file, task and category. Set outcome to failure. Add one independent success row with category and outcome success and a relative local file path. Give both the same unique pair, task, operator, batch and date, using pseudonyms. Mark reviewed as yes only after verification. Set dataset to a known time-major joint-state dataset key in each trusted local HDF5. Verify equivalent sampling rates, units and trimming upstream. Only the first shape dimension is used.

```sh
python3 -m egooddball.robomind --catalog catalog.json --root ROOT --pairs pairs.csv --output matched
python3 -m egooddball audit --input matched/lengths.csv --output lengths
```

The first command returns per-task length distributions and length AUROC with longer predicting failure and half credit for ties. The second computes hindsight bAcc ceilings. Missing matching keys block matched analysis. If exact matching is infeasible, document the limitation and predefine a separate first-frames batch leakage control before any image study. Freeze task selection from metadata with a fixed seed before viewing video. Keep onset review independent and blinded. These steps do not authorize a second-stage experiment.
