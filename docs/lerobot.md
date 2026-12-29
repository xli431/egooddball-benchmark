# LeRobot integration

EgoOddball reads one local snapshot. The adapter does not use the Hub, import robot code, decode video, read actions, fit a monitor or infer outcomes.

| Metadata layout | Required files besides meta/info.json | Dependency |
|---|---|---|
| v3.0 | meta/episodes/chunk-*/file-*.parquet | PyArrow, via `python3 -m pip install '.[parquet]'` |
| v2.1 | meta/episodes.jsonl | Standard library |

## 1. Inspect the inventory

```sh
egooddball lerobot --input /path/to/dataset --output inventory
```

The dataset root contains meta/. Use a complete, immutable set of episode metadata. Inventory validates codebase_version, fps, total_episodes and total_frames. It requires unique, contiguous zero-based episode indices, positive lengths and nonempty task lists. On v3 it checks that global frame ranges [dataset_from_index, dataset_to_index) tile the dataset in episode order. It cannot verify the contents of unseen videos or frame tables.

- inventory.html shows lengths and task coverage.
- inventory.json records declared tasks, lengths, version and SHA-256 hashes of metadata files. Task descriptions may contain private text.
- outcomes.csv contains one row per episode. Keep the metadata_sha256 and length fields when filling the two blank columns. The digest identifies the metadata snapshot, not the underlying videos.

## 2. Add independently verified labels

```sh
egooddball lerobot --input /path/to/dataset --outcomes inventory/outcomes.csv --output lengths
```

Supply episode_index, split (CAL, DEV or TEST) and failure (1 failed, 0 succeeded). Use TEST alone for the length ceiling. Define success, timeout handling, recording exclusions and splits before examining scores. A completed recording, a done flag, a timeout or the dataset's train split alone do not supply these labels. Never invent outcomes for demonstrations. Unknown or censored cases require an independently defined eligible snapshot. The adapter rejects partial coverage rather than silently omitting rows.

For an episode with multiple instructions, supply an extra task column choosing exactly one declared task. For an episode with one instruction, omit the column or repeat the exact instruction. The optional length and metadata_sha256 fields must match if present. Without a digest, independently confirm dataset identity and episode order.

For a known regular grid starting at step 0 with immediate arrival, add e.g. `--clock-stride 4` and provide successful CAL episodes. Never infer cadence from video frame rate alone.

## 3. Compare monitors

```sh
egooddball lerobot --input /path/to/dataset --outcomes inventory/outcomes.csv \
  --scores scores.csv --output audit-run --landmarks .25 .5 .75 --seed 42
```

Score file header:

```csv
episode_index,frame_index,available_step,score
```

Use zero-based frame_index **within the episode**, not global index or video offset. available_step is the first episode-local decision frame at which that result was usable, including inference delay. Align timestamps upstream. Do not backdate a late result. The horizon is the full recorded length even with sparse scores. Each episode needs at least one update. Late rows are counted and cannot trigger alarms.

For a shared grid use score_a,score_b instead of score. For different grids run separate audits. Both sidecars support CSV, JSONL and Parquet. An optional metadata_sha256 column in the scores file binds it to the inventory as well. Labels belong only in the outcome table. See [metrics, uncertainty and interpretation](toolkit.md).

## Validation and scope

The [public PushT snapshot](https://huggingface.co/datasets/lerobot/pusht/tree/7628202a2180972f291ba1bc6723834921e72c19/meta) has 206 episodes and 25,650 frames at 10 FPS. Only info.json and the episode shard were used. The inventory returned lengths 49–246 frames (median 122). This compatibility check does not reproduce FIPER or supply failure labels. No public sample data is bundled.

The [synthetic example](../examples/lerobot/) exercises the v2.1 metadata layout, labels and delayed scores without media. It is a minimal adapter fixture, not a full training dataset. The tests also partition its metadata across v3 shards and compare results with the flat CSV audit. Pass --synthetic for your own artificial datasets.
