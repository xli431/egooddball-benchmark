# SPDX-License-Identifier: Apache-2.0
"""Evaluate a recorded synchronous risk stream on EO-replay-1. No model execution."""
import argparse
import csv
import hashlib
import json
import math
import sys
from pathlib import Path

from egooddball import suites as s


def cohort(name):
    start, cal, total = {"pilot": (713000, 96, 256), "replication": (714000, 384, 1024)}[name]
    data = s.load("pusht" if name == "pilot" else name)
    return {start+i: row for i, row in enumerate(s.parse(data, start, cal, total))}


def read_scores(lines, rows):
    reader = csv.DictReader(lines)
    fields = ["seed", "step", "available", "risk"]
    if reader.fieldnames != fields:
        raise ValueError("Expected " + ",".join(fields))
    required = {(k, step) for k, (_, _, _, seq) in rows.items() for step, _, _ in seq}
    scores = {}
    for r in reader:
        if None in r or None in r.values():
            raise ValueError("Malformed record")
        key = int(r["seed"]), int(r["step"])
        value = float(r["risk"])
        if key not in required or key in scores:
            raise ValueError("Unexpected or duplicate call at " + str(key))
        if int(r["available"]) != key[1] or not math.isfinite(value):
            raise ValueError("Expected finite, synchronous score at " + str(key))
        scores[key] = value
    if len(scores) != len(required):
        raise ValueError("Missing scheduled calls")
    return scores


def compare(rows, scores):
    records = [(split, length, label, [(t, scores[k,t]) for t, _, _ in seq])
               for k, (split, length, label, seq) in rows.items()]
    cal = [seq for split, _, y, seq in records if split == "CAL" and not y]
    if len(cal) < 5:
        raise ValueError("Insufficient successful calibration episodes")
    thresholds = [s.quantile([max(a[i] for a in seq) for seq in cal], .95) for i in (0, 1)]
    if not all(map(math.isfinite, thresholds)):
        raise ValueError("Calibration overflow")
    result = {}
    for name, limit in [("full",15), ("before50",5), ("unfinished50",5)]:
        test = [(y, seq[:limit]) for split, length, y, seq in records if split == "TEST"
                and (name != "unfinished50" or length > 50)]
        labels = [y for y, _ in test]
        baseline = None
        result[name] = {}
        for i, key in enumerate(("clock", "candidate")):
            maxima = [max(a[i] for a in seq) for _, seq in test]
            alarms = [int(x > thresholds[i]) for x in maxima]
            r = s.metrics(labels, maxima, alarms)
            if r is None:
                raise ValueError("Both classes required")
            if i == 0:
                baseline = alarms
            r["threshold"] = thresholds[i]
            r["alarms"] = sum(alarms)
            r["delta"] = r["bacc"] - result[name]["clock"]["bacc"] if i else 0.
            r["ci95"] = s.interval(labels, alarms, baseline) if i else [0., 0.]
            result[name][key] = r
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cohort", choices=["pilot", "replication"], required=True)
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--example", action="store_true", help="Print command-gap scores as CSV")
    mode.add_argument("--scores", type=Path)
    args = ap.parse_args()
    rows = cohort(args.cohort)
    if args.example:
        w = csv.writer(sys.stdout)
        w.writerow(["seed", "step", "available", "risk"])
        for seed, (_, _, _, seq) in rows.items():
            for t, gap, _ in seq:
                w.writerow([seed, t, t, gap])
        return
    raw = args.scores.read_bytes()
    scores = read_scores(raw.decode("utf-8-sig").splitlines(), rows)
    print(json.dumps(dict(status="local diagnostic, unverified", cohort=args.cohort,
                          scores_sha256=hashlib.sha256(raw).hexdigest(),
                          windows=compare(rows, scores)), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
