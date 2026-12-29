# SPDX-License-Identifier: Apache-2.0
"""A common, explicitly specified reference pipeline. No future observations."""
from collections import Counter
from math import ceil, floor
from random import Random
from statistics import mean


def ceiling(test):
    counts = Counter((e["n"], e["y"]) for e in test)
    pos = sum(e["y"] for e in test)
    neg = len(test) - pos
    if not pos or not neg:
        return None
    # Sweep the possible first alarm steps. Ties leave the risk set together.
    tp, tn, best = pos, 0, 0.5
    for n in sorted({e["n"] for e in test}):
        tp -= counts[n, 1]
        tn += counts[n, 0]
        best = max(best, 0.5 * (tp / pos + tn / neg))
    return best


def threshold(cal, key, q, method):
    maxima = [
        max(t if key == "clock" else s[key] for _, t, s in e["events"]) for e in cal
    ]
    maxima.sort()
    ix = q * (len(cal) - 1)
    if method == "higher":
        return maxima[ceil(ix)]
    weight = ix - floor(ix)
    return (1 - weight) * maxima[floor(ix)] + weight * maxima[ceil(ix)]


def alarm(e, key, cut):
    # Same observation and result-arrival grid for the clock and all monitors.
    return next(
        (a for a, t, s in e["events"] if (t if key == "clock" else s[key]) > cut), None
    )


def credits(group, key, horizon, limit=None):
    result = []
    for e in group:
        a = e["alarms"][key]
        hit = a is not None and (limit is None or a < limit)
        if not e["y"]:
            result.append(float(not hit))
        elif hit and limit is None and horizon > 1:
            result.append(1 - a / (horizon - 1))
        else:
            result.append(float(hit))
    return result


def balanced(group, values):
    parts = [[v for e, v in zip(group, values) if e["y"] == y] for y in (0, 1)]
    return 0.5 * sum(map(mean, parts)) if all(parts) else None


def interval(group, diff, draws, seed):
    # Pair first, then resample entire episodes separately within each outcome.
    parts = [[v for e, v in zip(group, diff) if e["y"] == y] for y in (0, 1)]
    if not draws or min(map(len, parts)) < 5:
        return None
    rng = Random(seed)
    samples = sorted(
        0.5 * sum(sum(rng.choices(v, k=len(v))) / len(v) for v in parts)
        for _ in range(draws)
    )
    return [samples[floor(0.025 * (draws - 1))], samples[ceil(0.975 * (draws - 1))]]


def compare(group, keys, horizon, limit, draws, seed):
    counts = [sum(e["y"] == y for e in group) for y in (0, 1)]
    out = dict(
        success=counts[0],
        failure=counts[1],
        metrics={},
        no_score_yet=sum(
            not e["events"] or (limit is not None and e["events"][0][0] >= limit)
            for e in group
        ),
    )
    if min(counts) < (5 if limit is not None else 1):
        out["reason"] = "Insufficient outcome support"
        return out
    base = credits(group, "clock", horizon, limit if limit is not None else horizon)
    for k in keys:
        v = credits(group, k, horizon, limit if limit is not None else horizon)
        diff = [a - b for a, b in zip(v, base)]
        m = dict(
            bacc=balanced(group, v),
            delta_bacc=balanced(group, diff),
            ci95=interval(group, diff, draws, seed) if k != "clock" else None,
        )
        if limit is None:
            m["twa"] = (
                balanced(group, credits(group, k, horizon)) if horizon > 1 else None
            )
        out["metrics"][k] = m
    return out


def audit(
    tasks,
    streams,
    landmarks=(0.25, 0.5, 0.75),
    q=0.95,
    draws=1000,
    seed=42,
    stride=None,
    method="higher",
):
    result = {}
    for task, episodes in tasks.items():
        cal = [e for e in episodes if e["split"] == "CAL" and not e["y"]]
        dev = [e for e in episodes if e["split"] == "DEV"]
        test = [e for e in episodes if e["split"] == "TEST"]
        if not test:
            raise ValueError(f"{task}: missing TEST")
        horizon = max(e["n"] for e in test)
        r = result[task] = dict(
            n_test=len(test),
            n_cal_success=len(cal),
            n_dev=len(dev),
            horizon=horizon,
            ceiling=ceiling(test),
            lengths={},
        )
        for y, label in enumerate(("success", "failure")):
            lengths = [e["n"] for e in test if e["y"] == y]
            r["lengths"][label] = dict(
                count=len(lengths),
                mean=mean(lengths) if lengths else None,
                at_max=lengths.count(horizon),
            )
        if not streams and stride is None:
            continue
        if stride is not None:
            if streams or stride < 1:
                raise ValueError(
                    "Clock stride is only for metadata without monitor scores"
                )
            for e in episodes:
                # Calibration only needs the final observed step. First alarm
                # is computed analytically below rather than expanding logs.
                last = (e["n"] - 1) // stride * stride
                e["events"] = [(last, last, {})]
        if not cal or any(not e["events"] for e in cal):
            raise ValueError(f"{task}: need CAL successes with on-time scores in each")
        keys = ["clock"] + streams
        cuts = r["thresholds"] = {k: threshold(cal, k, q, method) for k in keys}
        for e in dev + test:
            if stride:
                first = (floor(cuts["clock"] / stride) + 1) * stride
                e["alarms"] = {"clock": first if first < e["n"] else None}
                e["events"] = [(0, 0, {})]
                r["clock_alarm_step"] = first
            else:
                e["alarms"] = {k: alarm(e, k, cuts[k]) for k in keys}
        r["late_test_rows"] = sum(e["late"] for e in test)
        r["dev_choice"] = None
        if len(streams) > 1 and len({e["y"] for e in dev}) == 2:
            H = max(e["n"] for e in dev)
            r["dev_choice"] = max(
                streams, key=lambda k: balanced(dev, credits(dev, k, H, H))
            )
        r["full"] = compare(test, keys, horizon, None, draws, seed)
        r["landmarks"] = {}
        for frac in landmarks:
            L = floor(horizon * frac)
            risk = [e for e in test if e["n"] > L]
            cell = dict(step=L, **compare(risk, keys, horizon, L, draws, seed))
            if not L:
                cell.update(reason="Empty prefix", metrics={})
            if cell["metrics"]:
                full = r["full"]["metrics"]
                cell["reversals"] = [
                    [a, b]
                    for i, a in enumerate(keys)
                    for b in keys[i + 1 :]
                    if (full[a]["bacc"] - full[b]["bacc"])
                    * (cell["metrics"][a]["bacc"] - cell["metrics"][b]["bacc"])
                    < 0
                ]
            r["landmarks"][str(frac)] = cell
    return result
