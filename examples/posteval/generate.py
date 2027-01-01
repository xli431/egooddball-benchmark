# SPDX-License-Identifier: Apache-2.0
"""Create a small fictional LeRobot evaluation and fixed-span latent traces."""
import csv, json
from pathlib import Path


def generate(path):
    path.mkdir(parents=True, exist_ok=True)
    entries = []
    with (path / "lengths.csv").open("w", newline="") as lengths, (
        path / "latent.jsonl"
    ).open("w") as traces:
        w = csv.writer(lengths, lineterminator="\n")
        w.writerow(["task_group", "task_id", "episode_ix", "seed", "length", "split"])
        for i in range(20):
            success = i < 12
            n = 8 + i % 4 if success else 16
            entries.append(dict(episode_ix=i, seed=100 + i, success=success))
            w.writerow(["toy", 0, i, 100 + i, n, "CAL" if i < 6 else "TEST"])
            for t in range(0, n - 2, 2):
                # Deliberately inject a cue in some failures and one success.
                x = 1 if t == 2 and i in (7, 12, 13, 14, 15, 16) else 0.1
                r = dict(
                    task_group="toy",
                    task_id=0,
                    episode_ix=i,
                    seed=100 + i,
                    source_step=t,
                    target_step=t + 2,
                    prediction_ready=t + 1,
                    target_ready=t + 2,
                    available_step=t + 3,
                    predicted=[0, 0],
                    observed=[x, 0],
                )
                traces.write(json.dumps(r) + "\n")
    # Two invented signals with a common arrival grid.
    with (path / "updates.csv").open("w", newline="") as updates:
        w = csv.writer(updates, lineterminator="\n")
        w.writerow(["task_group", "task_id", "episode_ix", "seed", "observed_step",
                    "available_step", "score_timer", "score_cue"])
        for line in (path / "latent.jsonl").read_text().splitlines():
            trace = json.loads(line)
            w.writerow([trace[k] for k in ("task_group", "task_id", "episode_ix", "seed",
                                          "target_step", "available_step", "target_step")]
                       + [trace["observed"][0]])
    data = dict(
        synthetic=True,
        per_task=[dict(task_group="toy", task_id=0, metrics=dict(per_episode=entries))],
    )
    (path / "eval_info.json").write_text(json.dumps(data, indent=2) + "\n")


if __name__ == "__main__":
    generate(Path(__file__).parent)
