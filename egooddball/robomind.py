# SPDX-License-Identifier: Apache-2.0
"""Offline RoboMIND metadata inventory and reviewed pair importer. No image reads."""
import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from bisect import bisect_left, bisect_right
from .__main__ import staging_directory
from .lerobot import digest

DATASET = "x-humanoid-robomind/RoboMIND"
FIELDS = "trajectory_id task category pair outcome operator batch date reviewed file dataset".split()


def inventory(api):
    if api["id"] != DATASET or not api["sha"]:
        raise ValueError("Expected a versioned RoboMIND dataset listing")
    records = {}
    for entry in api["siblings"]:
        path = entry["rfilename"]
        if not (
            path.startswith("failure_data/") and path.endswith("/data/trajectory.hdf5")
        ):
            continue
        parts = path.split("/")
        if len(parts) not in (5, 6):
            raise ValueError("Unexpected failure layout")
        key = hashlib.sha256(path.encode()).hexdigest()
        if key in records:
            raise ValueError("Repeated catalog entry")
        records[key] = dict(
            trajectory_id=key,
            task=parts[1],
            category=parts[2] if len(parts) == 6 else "unclassified",
            file=path,
        )
    if not records:
        raise ValueError("No failure trajectory paths")
    return records


def frame_count(path, key):
    import h5py

    with h5py.File(path, "r") as f:
        item = f
        for part in key.strip("/").split("/"):
            if (
                not part
                or not isinstance(item, h5py.Group)
                or not isinstance(item.get(part, getlink=True), h5py.HardLink)
            ):
                raise ValueError("Use a local HDF5 dataset")
            item = item[part]
        if (
            not isinstance(item, h5py.Dataset)
            or not item.shape
            or not item.shape[0]
            or item.is_virtual
            or item.external
        ):
            raise ValueError("Missing or external trajectory time dimension")
        return item.shape[0]


def matched(rows, records, root):
    pairs = defaultdict(dict)
    files = set()
    for r in rows:
        if not r["pair"]:
            continue
        y = r["outcome"]
        if (
            y not in ("success", "failure")
            or r["reviewed"] != "yes"
            or not r["task"].strip()
        ):
            raise ValueError("Each paired record requires a reviewed outcome and task")
        if y == "failure":
            src = records[r["trajectory_id"]]
            if src["category"] != "失败放置" or any(src[k] != r[k] for k in src):
                raise ValueError(
                    "Failure outside predeclared category or path mismatch"
                )
        elif r["file"].startswith("failure_data/") or r["category"] != "success":
            raise ValueError("Expected independent success reference")
        path = (root / r["file"]).resolve()
        if (
            not path.is_relative_to(root.resolve())
            or path in files
            or y in pairs[r["pair"]]
            or (
                y == "success"
                and path.is_relative_to((root / "failure_data").resolve())
            )
        ):
            raise ValueError("Repeated or invalid trajectory")
        files.add(path)
        pairs[r["pair"]][y] = (r, frame_count(path, r["dataset"]))
    if not pairs:
        raise ValueError("No reviewed pairs")
    data = defaultdict(list)
    for pair, p in sorted(pairs.items()):
        if set(p) != {"failure", "success"}:
            raise ValueError("Incomplete pair")
        a, b = p["failure"][0], p["success"][0]
        if any(
            not a[k].strip() or a[k] != b[k]
            for k in ("task", "operator", "batch", "date")
        ):
            raise ValueError("Require task, operator, batch and date match")
        for y, (r, n) in p.items():
            data[r["task"]].append(
                dict(
                    id=r["trajectory_id"]
                    if y == "failure"
                    else hashlib.sha256(r["file"].encode()).hexdigest(),
                    task=r["task"],
                    failure=int(y == "failure"),
                    length=n,
                )
            )
    return data


def stats(rows):
    s, f = [sorted(r["length"] for r in rows if r["failure"] == y) for y in (0, 1)]
    auc = sum(bisect_left(s, t) + bisect_right(s, t) for t in f) / (2 * len(s) * len(f))
    return dict(success_lengths=s, failure_lengths=f, length_auroc=auc)


def write(path, fields, rows):
    with path.open("w", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("catalog", "output", "pairs", "root"):
        p.add_argument("--" + name, type=Path, required=name in ("catalog", "output"))
    args = p.parse_args()
    if bool(args.pairs) != bool(args.root):
        p.error("Use --pairs with --root")
    api = json.loads(args.catalog.read_text())
    records = inventory(api)
    counts = Counter(r["category"] for r in records.values())
    result = dict(
        revision=api["sha"],
        catalog_sha256=digest(args.catalog),
        files=len(api["siblings"]),
        trajectories=len(records),
        tasks=len(set(r["task"] for r in records.values())),
        categories=counts,
        candidate_count=counts["失败放置"],
        matched=None,
    )
    with staging_directory(args.output) as stage:
        write(stage / "inventory.csv", FIELDS, records.values())
        if args.pairs:
            with args.pairs.open(encoding="utf-8-sig", newline="") as f:
                data = matched(csv.DictReader(f), records, args.root)
            result.update(
                pairs_sha256=digest(args.pairs),
                matched={k: stats(v) for k, v in data.items()},
            )
            write(
                stage / "lengths.csv",
                ["id", "task", "failure", "length"],
                [row for rows in data.values() for row in rows],
            )
        (stage / "summary.json").write_text(
            json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        )
    print(args.output / "summary.json")


if __name__ == "__main__":
    main()
