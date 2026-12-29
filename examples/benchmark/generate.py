# SPDX-License-Identifier: Apache-2.0
"""Deterministic synthetic score exports for the toy LeRobot fixture."""
import json
import csv
from pathlib import Path

root = Path(__file__).resolve().parent
with (root / "scores.csv").open("w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(
        [
            "episode_index",
            "frame_index",
            "available_step",
            "score_timer",
            "score_cue",
            "score_sum",
        ]
    )
    for line in (root.parent / "lerobot/meta/episodes.jsonl").read_text().splitlines():
        e = json.loads(line)
        i = e["episode_index"]
        for t in range(e["length"]):
            w.writerow(
                [
                    i,
                    t,
                    t,
                    t + 1,
                    2 if t == 1 and i in (10, 15, 16, 17, 18) else (i % 5 + 1) / 10,
                    (t + 1) * (1.6 if i in (10, 11, 15, 16, 17) else 1),
                ]
            )
