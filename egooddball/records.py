# SPDX-License-Identifier: Apache-2.0
"""Read one shared decision grid per episode, or one metadata row per episode."""
import csv
import json
import math
from pathlib import Path


def rows(path):
    ext = path.suffix.lower()
    if ext == ".parquet":
        try:
            import pyarrow.parquet as pq
        except ImportError:
            raise ValueError(
                "Install the optional parquet extra: pip install '.[parquet]'"
            ) from None
        for batch in pq.ParquetFile(path).iter_batches():
            yield from batch.to_pylist()
        return
    with path.open(encoding="utf-8-sig", newline="") as f:
        if ext == ".csv":
            reader = csv.DictReader(f)
            if len(set(reader.fieldnames or [])) != len(reader.fieldnames or []):
                raise ValueError("Duplicate CSV columns")
            yield from reader
        elif ext == ".jsonl":
            for line in f:
                if line.strip():
                    yield json.loads(line)
        elif ext == ".json":
            data = json.load(f)
            if not isinstance(data, dict) or not isinstance(data.get("episodes"), list):
                raise ValueError("JSON requires an episodes array")
            for ep in data["episodes"]:
                meta = {k: ep[k] for k in ("id", "task", "length", "failure", "split")}
                if "scores" not in ep:
                    yield meta
                elif not ep["scores"]:
                    raise ValueError("Empty scores array")
                else:
                    for s in ep["scores"]:
                        yield dict(
                            meta,
                            observed_step=s["observed_step"],
                            available_step=s["available_step"],
                            score=s["score"],
                        )
        else:
            raise ValueError("Expected CSV, JSONL, JSON or Parquet")


def integer(x):
    if type(x) is int or (isinstance(x, str) and x.isascii() and x.isdigit()):
        return int(x)
    raise ValueError("Expected a nonnegative integer")


def read(path):
    return read_rows(rows(Path(path)))


def read_rows(records):
    episodes = {}
    streams = None
    for i, row in enumerate(records, 1):
        try:
            if not isinstance(row, dict) or None in row:
                raise ValueError("Malformed row")
            names = sorted(k for k in row if k == "score" or k.startswith("score_"))
            if streams is None:
                streams = names
            if names != streams or "score_" in names:
                raise ValueError("Inconsistent score columns")
            if not names and ("available_step" in row or "observed_step" in row):
                raise ValueError("Step records require score or score_NAME")
            eid, task = row["id"], row["task"]
            if any(
                not isinstance(v, str) or not v.strip() or not v.isprintable()
                for v in (eid, task)
            ):
                raise ValueError("Use nonempty printable string IDs and tasks")
            split = row.get("split", "TEST" if not names else None)
            y, n = integer(row["failure"]), integer(row["length"])
            if split not in ("CAL", "DEV", "TEST") or y not in (0, 1) or n < 1:
                raise ValueError("Bad split, failure or length")
            meta = dict(task=task, split=split, y=y, n=n)
            if eid in episodes and (
                not names or any(episodes[eid][k] != v for k, v in meta.items())
            ):
                raise ValueError("Repeated ID or conflicting episode metadata/split")
            ep = episodes.setdefault(eid, dict(meta, eid=eid, events={}, late=0))
            if names:
                t, a = integer(row["observed_step"]), integer(row["available_step"])
                if not 0 <= t < n or a < t or t in ep["events"]:
                    raise ValueError(
                        "Duplicate observation or invalid observation/arrival time"
                    )
                scores = {k: float(row[k]) for k in names if type(row[k]) is not bool}
                if len(scores) != len(names) or not all(
                    map(math.isfinite, scores.values())
                ):
                    raise ValueError("Scores must be finite")
                ep["events"][t] = (a, scores)
                ep["late"] += int(a >= n)
        except (KeyError, TypeError, ValueError, OverflowError) as e:
            raise ValueError(f"Record {i}: {e}") from None
    if not episodes:
        raise ValueError("No records")
    tasks = {}
    for eid, ep in sorted(episodes.items()):
        ep["events"] = sorted(
            (a, t, s) for t, (a, s) in ep["events"].items() if a < ep["n"]
        )
        tasks.setdefault(ep["task"], []).append(ep)
    return tasks, streams
