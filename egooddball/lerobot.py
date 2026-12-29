# SPDX-License-Identifier: Apache-2.0
"""Offline adapter. Never load images, actions, videos or remote code."""
import csv
import hashlib
import json
import math
from collections import Counter
from statistics import median
from html import escape
from .report import STYLE

from .records import integer, rows, read_rows


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1048576), b""):
            h.update(chunk)
    return h.hexdigest()


def parquet_rows(path):
    try:
        import pyarrow.parquet as pq
    except ImportError:
        raise ValueError(
            "LeRobot v3 requires PyArrow. Install pip install '.[parquet]'"
        ) from None
    required = [
        "episode_index",
        "length",
        "tasks",
        "dataset_from_index",
        "dataset_to_index",
    ]
    f = pq.ParquetFile(path)
    if not set(required).issubset(f.schema_arrow.names):
        raise ValueError(f"{path.name}: missing LeRobot episode metadata columns")
    for batch in f.iter_batches(columns=required):
        yield from batch.to_pylist()


def inventory(root):
    info_path = root / "meta/info.json"
    info = json.loads(info_path.read_text(encoding="utf8"))
    if not isinstance(info, dict):
        raise ValueError("Invalid meta/info.json")
    version = info["codebase_version"]
    fps = info["fps"]
    if type(fps) not in (float, int) or not math.isfinite(fps) or fps <= 0:
        raise ValueError("Invalid recording fps")
    if version == "v3.0":
        files = sorted((root / "meta/episodes").glob("chunk-*/*.parquet"))
        reader = parquet_rows
    elif version == "v2.1":
        files = [root / "meta/episodes.jsonl"]
        reader = rows
    else:
        raise ValueError(f"Unsupported LeRobot version: {version}")
    if not files:
        raise ValueError("No episode shards under meta/episodes/chunk-*")
    entries = {}
    hashes = {}
    for path in [info_path, *files]:
        hashes[path.relative_to(root).as_posix()] = digest(path)
    for path in files:
        for r in reader(path):
            if not isinstance(r, dict):
                raise ValueError("Expected episode metadata objects")
            i, n = integer(r["episode_index"]), integer(r["length"])
            if i < 0 or i in entries or n <= 0:
                raise ValueError(f"Duplicate or invalid episode {i} or length")
            tasks = r["tasks"]
            if (
                not isinstance(tasks, list)
                or not tasks
                or not all(
                    isinstance(t, str) and t.strip() and t.isprintable() for t in tasks
                )
            ):
                raise ValueError(f"Missing or invalid tasks for episode {i}")
            entries[i] = dict(length=n, tasks=tasks)
            if version == "v3.0":
                entries[i]["start"] = integer(r["dataset_from_index"])
                entries[i]["end"] = integer(r["dataset_to_index"])
    count = integer(info["total_episodes"])
    if (
        not entries
        or len(entries) != count
        or min(entries) != 0
        or max(entries) != count - 1
    ):
        raise ValueError(
            "Incomplete episode coverage: expected contiguous episode_index from 0"
        )
    offset = 0
    for i in range(count):
        ep = entries[i]
        if version == "v3.0" and (
            ep["start"] != offset or ep["end"] != offset + ep["length"]
        ):
            raise ValueError(f"Inconsistent frame offsets or length at episode {i}")
        offset += ep["length"]
    if offset != integer(info["total_frames"]):
        raise ValueError("Sum of episode lengths differs from total_frames")
    fingerprint = hashlib.sha256(
        json.dumps(hashes, sort_keys=True).encode()
    ).hexdigest()
    return entries, dict(
        synthetic=info.get("synthetic") is True,
        version=version,
        fps=fps,
        episodes=count,
        frames=offset,
        metadata_sha256=fingerprint,
        files=hashes,
    )


def write_inventory(out, entries, manifest):
    report = dict(
        manifest, records=[dict(episode_index=i, **entries[i]) for i in sorted(entries)]
    )
    (out / "inventory.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf8"
    )
    lengths = sorted(ep["length"] for ep in entries.values())
    fps = manifest["fps"]
    n_bins = min(12, lengths[-1] - lengths[0] + 1)
    width = math.ceil((lengths[-1] - lengths[0] + 1) / n_bins)
    counts = Counter((v - lengths[0]) // width for v in lengths)
    tasks = Counter(t for e in entries.values() for t in set(e["tasks"]))
    badge = "SYNTHETIC / " if manifest["synthetic"] else ""
    html = [
        f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>LeRobot inventory</title><style>{STYLE}</style><header><small>{badge}EGOODDBALL / LEROBOT {manifest["version"]}</small><h1>Recorded episodes</h1><p>{len(entries):,} episodes · {manifest["frames"]:,} frames · {fps:g} FPS</p></header>',
        "<section><b>Outcomes needed</b><p>Fill split and failure in outcomes.csv before scoring. Recording length alone cannot establish which episodes failed.</p></section>",
        f"<section><h2>Length in frames</h2><p>Min {lengths[0]} · median {median(lengths):g} · max {lengths[-1]}</p><table><tr><th>Frames</th><th>Episodes</th></tr>",
    ]
    for j in range(max(counts) + 1):
        lo = lengths[0] + j * width
        hi = min(lo + width - 1, lengths[-1])
        label = str(lo) if lo == hi else f"{lo}–{hi}"
        html.append(
            f'<tr><td>{label}</td><td><i style="width:{counts[j]/max(counts.values())*65:.2f}%"></i>{counts[j]}</td></tr>'
        )
    html.append(
        "</table></section><section><h2>Task coverage</h2><p>Episodes with multiple tasks count once per listed task.</p><table>"
    )
    for task, count in tasks.most_common():
        html.append(
            f'<tr><td style="white-space:normal">{escape(task)}</td><td>{count}</td></tr>'
        )
    html.append("</table></section></html>")
    (out / "inventory.html").write_text("\n".join(html), encoding="utf8")
    # Avoid exporting free text from instructions into spreadsheet cells.
    with (out / "outcomes.csv").open("w", encoding="utf8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            ["episode_index", "length", "split", "failure", "metadata_sha256"]
        )
        for i in sorted(entries):
            writer.writerow(
                [i, entries[i]["length"], "", "", manifest["metadata_sha256"]]
            )


def external(path):
    if path.suffix.lower() not in (".csv", ".jsonl", ".parquet"):
        raise ValueError("LeRobot sidecars require CSV, JSONL or Parquet")
    for r in rows(path):
        if not isinstance(r, dict) or None in r:
            raise ValueError("Malformed sidecar record")
        yield r


def join(entries, manifest, outcomes, scores):
    labels = {}
    for r in external(outcomes):
        i = integer(r["episode_index"])
        if i not in entries or i in labels:
            raise ValueError(f"Unknown or duplicate outcome for episode {i}")
        ep = entries[i]
        if (
            "metadata_sha256" in r
            and r["metadata_sha256"] != manifest["metadata_sha256"]
        ):
            raise ValueError("Outcome metadata fingerprint mismatch")
        if "length" in r and integer(r["length"]) != ep["length"]:
            raise ValueError(f"Outcome length mismatch at episode {i}")
        if r.get("split") not in ("CAL", "DEV", "TEST") or str(
            r.get("failure")
        ) not in ("0", "1"):
            raise ValueError(
                f"Provide explicit CAL/DEV/TEST and failure 0 or 1 for episode {i}"
            )
        task = r.get("task")
        if len(ep["tasks"]) == 1 and task is None:
            task = ep["tasks"][0]
        if task not in ep["tasks"]:
            raise ValueError(
                f"Choose one declared task for episode {i} in the outcomes file"
            )
        labels[i] = dict(
            id=str(i),
            length=ep["length"],
            task=task,
            split=r["split"],
            failure=r["failure"],
        )
    if len(labels) != len(entries):
        raise ValueError(f"Missing outcomes for {len(entries)-len(labels)} episodes")
    if scores is None:
        yield from labels.values()
        return
    seen = set()
    for r in external(scores):
        i = integer(r["episode_index"])
        if i not in labels:
            raise ValueError(f"Unknown score episode {i}")
        if (
            "metadata_sha256" in r
            and r["metadata_sha256"] != manifest["metadata_sha256"]
        ):
            raise ValueError("Score metadata fingerprint mismatch")
        reserved = set(r) & {
            "failure",
            "length",
            "task",
            "split",
            "id",
            "observed_step",
        }
        if reserved:
            raise ValueError(f"Unexpected score fields: {sorted(reserved)}")
        values = {k: v for k, v in r.items() if k == "score" or k.startswith("score_")}
        if not values:
            raise ValueError("Missing score or score_NAME")
        seen.add(i)
        yield dict(
            labels[i],
            observed_step=r["frame_index"],
            available_step=r["available_step"],
            **values,
        )
    if len(seen) != len(labels):
        raise ValueError(f"Missing score logs for {len(labels)-len(seen)} episodes")


def load(root, outcomes, scores):
    entries, manifest = inventory(root)
    if outcomes is None:
        return entries, manifest, None
    manifest["outcomes_sha256"] = digest(outcomes)
    if scores is not None:
        manifest["scores_sha256"] = digest(scores)
    data = read_rows(join(entries, manifest, outcomes, scores))
    return entries, manifest, data
