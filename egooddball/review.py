# SPDX-License-Identifier: Apache-2.0
"""Deterministic public score replay. Never execute a submission."""
import argparse
import hashlib
import json
import math
import re
from pathlib import Path

from .core import audit
from .posteval import checked, outcomes
from .records import integer, read_rows, rows

FILES = ("eval_info.json", "lengths.csv", "reference.csv", "candidate.csv")
KEYS = {"task_group", "task_id", "episode_ix", "seed"}
STEPS = {"observed_step", "available_step"}
PROTOCOL = "EO1-q95-higher-2000-seed42"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def replay(root, demo=False):
    paths = [Path(root) / name for name in FILES]
    for p in paths:
        require(p.is_file() and not p.is_symlink() and 0 < p.stat().st_size <= 10_000_000,
                "Expected a regular input file of at most 10 MB")
    hashes = [digest(p.read_bytes()) for p in paths]
    info = json.loads(paths[0].read_text(encoding="utf-8-sig"))
    require(demo or info.get("synthetic", False) is False, "Synthetic data are demo only")
    eps = outcomes(info)
    metadata = {}
    for r in rows(paths[1]):
        require(set(r) == KEYS | {"split", "length"}, "Incorrect lengths header")
        k = checked(r, eps)
        n = integer(r["length"])
        require(k not in metadata and n > 0, "Duplicate episode or invalid length")
        require(eps[k]["length"] is None or integer(eps[k]["length"]) == n, "Length conflict")
        metadata[k] = dict(id=json.dumps(k), task=f"{k[0]}/{k[1]}", split=r["split"],
                           length=n, failure=eps[k]["failure"])
    require(metadata.keys() == eps.keys(), "Incomplete length coverage")

    def grid(path, name):
        result = {}
        for r in rows(path):
            require(set(r) == KEYS | STEPS | {name}, "Unexpected score columns")
            k = checked(r, eps)
            t, a = integer(r["observed_step"]), integer(r["available_step"])
            require(t < metadata[k]["length"] and a >= t and (k, t) not in result,
                    "Duplicate or invalid update")
            value = float(r[name])
            require(math.isfinite(value), "Nonfinite score")
            result[k, t] = (a, value)
        require({k for k, _ in result} == eps.keys(), "Incomplete episode coverage")
        return result

    ref = grid(paths[2], "score_reference")
    candidate = grid(paths[3], "score_candidate")
    require(ref.keys() == candidate.keys(), "Observation grid mismatch")
    require(all(ref[k][0] == candidate[k][0] for k in ref), "Arrival mismatch")
    tasks, streams = read_rows(dict(metadata[k], observed_step=t, available_step=a,
                                   score_reference=v, score_candidate=candidate[k, t][1])
                               for (k, t), (a, v) in ref.items())
    require(len(tasks) == 1, "One task per entry")
    task = next(iter(tasks))
    require(re.fullmatch(r"[\w .+/-]{1,100}", task), "Use a public task identifier")
    result = audit(tasks, streams, q=.95, method="higher", draws=2000, seed=42)[task]
    require(min(result["full"][k] for k in ("success", "failure")) >= 5, "Too few TEST outcomes")
    require(result["n_cal_success"] >= 5, "Too few CAL successes")
    require(hashes == [digest(p.read_bytes()) for p in paths], "Input changed during replay")
    code = digest(b''.join((Path(__file__).parent / name).read_bytes()
                           for name in ("review.py", "core.py", "posteval.py", "records.py")))
    group = digest(canonical([PROTOCOL, code, hashes[:3]]))
    report = dict(protocol=PROTOCOL, scorer=code, inputs=dict(zip(FILES, hashes)),
                  group=group, task=task, result=result, demo=demo)
    return report


def line(report):
    return ("DEMO" if report["demo"] else "EO1") + " " + digest(canonical(report))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    data = replay(args.directory, args.demo)
    with args.out.open("xb") as f:
        f.write(canonical(data) + b"\n")
    print(line(data))
