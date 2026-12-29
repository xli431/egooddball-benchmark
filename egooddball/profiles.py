# SPDX-License-Identifier: Apache-2.0
"""Calibration and first-alarm replay from precomputed scores."""
import math
from itertools import accumulate


def quantile(values, q):
    v = sorted(values)
    x = q * (len(v) - 1)
    lo, hi = math.floor(x), math.ceil(x)
    return v[lo] + (v[hi] - v[lo]) * (x - lo)


def replay(cal, test, config, clock=False):
    style = config["rule"]
    q = config["q"]
    w = config.get("window", 1)
    fiper = style in ("fiper_ct", "fiper_tvt")
    if style not in ("sentinel_t_iid", "sentinel_ep_iid_cum") and not fiper:
        raise ValueError("Unknown evaluation rule")
    if type(q) not in (float, int) or not 0 < q < 1:
        raise ValueError("Invalid profile quantile")
    if not fiper and "window" in config:
        raise ValueError("Sentinel takes exported scores without extra smoothing")
    if w != "all" and (type(w) is not int or w < 1):
        raise ValueError("Expected a positive window or all")
    if set(config) - {"rule", "q", "window", "stream"}:
        raise ValueError("Unknown setting field")

    def trace(e):
        if fiper:
            if len(e["events"]) != e["n"] or any(
                a != i or t != i for i, (a, t, s) in enumerate(e["events"])
            ):
                raise ValueError("FIPER replay requires dense synchronous scores")
            v = [
                (t + 1 if clock else s[config["stream"]]) + 1e-6
                for _, t, s in e["events"]
            ]
            if min(v) <= 0:
                raise ValueError(
                    "FIPER add_small_score profile requires nonnegative input"
                )
            values = (
                list(accumulate(v))
                if w == "all"
                else [sum(v[max(0, i - w + 1) : i + 1]) for i in range(len(v))]
            )
            return list(enumerate(values))
        # ep_iid_cum consumes the detector's already cumulative export.
        return [(a, t if clock else s[config["stream"]]) for a, t, s in e["events"]]

    traces = [trace(e) for e in cal]
    if not traces or any(not t for t in traces):
        raise ValueError("Missing usable CAL success scores")
    if style == "fiper_tvt":
        by_step = {}
        for trace_rows in traces:
            for i, value in trace_rows:
                by_step.setdefault(i, []).append(value)
        cuts = [quantile(v, q) for v in by_step.values()]
        tail = sum(cuts) / len(cuts)
    else:
        values = (
            [v for r in traces for _, v in r]
            if style == "sentinel_t_iid"
            else [max(v for _, v in r) for r in traces]
        )
        cuts = [quantile(values, q)]
        tail = cuts[0]
    if not all(math.isfinite(t) for t in cuts + [tail]):
        raise ValueError("Non-finite calibration")

    def first(e):
        for a, v in trace(e):
            cut = cuts[a] if a < len(cuts) else tail
            if not math.isfinite(v):
                raise ValueError("Non-finite aggregated score")
            if v / cut > 1 if fiper else v >= cut:
                return a
        return None

    return [first(e) for e in test], cuts
