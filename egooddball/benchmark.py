# SPDX-License-Identifier: Apache-2.0
"""Within-task comparisons. Cross-fit selection and conditional rank stability."""
import hashlib
import math
import random
from itertools import combinations
from .profiles import replay, quantile
from .core import ceiling


def ranks(x):
    return {
        k: 1
        + sum(a > v for a in x.values())
        + (sum(a == v for a in x.values()) - 1) / 2
        for k, v in x.items()
    }


def tau(x, y):
    s = nx = ny = 0
    for a, b in combinations(x, 2):
        dx = (x[a] > x[b]) - (x[a] < x[b])
        dy = (y[a] > y[b]) - (y[a] < y[b])
        s += dx * dy
        nx += abs(dx)
        ny += abs(dy)
    return s / math.sqrt(nx * ny) if nx * ny else None


def summary(values):
    v = [x for x in values if x is not None]
    return [quantile(v, 0.025), quantile(v, 0.975)] if v else None


def compare(test, alarms, step, draws, seed):
    groups = [
        [
            i
            for i, e in enumerate(test)
            if e["y"] == y and (step is None or e["n"] > step)
        ]
        for y in (0, 1)
    ]
    cell = dict(step=step, success=len(groups[0]), failure=len(groups[1]))
    support = min(map(len, groups))
    if not support or (step is not None and (step == 0 or support < 5)):
        return dict(cell, reason="Insufficient landmark or outcome support")

    def score(times, s, f):
        def hit(i):
            return times[i] is not None and (step is None or times[i] < step)

        return round(
            (1 - sum(map(hit, s)) / len(s) + sum(map(hit, f)) / len(f)) / 2, 14
        )

    def measure(g):
        raw = {k: score(v[0], *g) for k, v in alarms.items()}
        clock = {k: score(v[1], *g) for k, v in alarms.items()}
        extra = {k: round(raw[k] - clock[k], 14) for k in raw}
        return raw, clock, extra

    x, c, y = measure(groups)
    rx, ry = ranks(x), ranks(y)
    methods = {
        k: dict(bacc=x[k], clock=c[k], delta=y[k], rank=rx[k], delta_rank=ry[k])
        for k in x
    }
    cell.update(methods=methods, tau_b=tau(x, y))
    if support < 5 or draws == 0:
        return dict(cell, bootstrap_draws=0)
    rng = random.Random(seed)
    samples = []
    for _ in range(draws):
        a, _, b = measure([rng.choices(g, k=len(g)) for g in groups])
        samples.append((a, b, ranks(a), ranks(b), tau(a, b)))

    def leaders(m):
        return {k for k, v in m.items() if v == max(m.values())}

    for k, m in methods.items():
        m["delta_ci95"] = summary([r[1][k] for r in samples])
        for j, label in enumerate(("rank", "delta_rank")):
            m[label + "_ci95"] = summary([r[j + 2][k] for r in samples])
            m[label + "_top_share"] = (
                sum(
                    (1 / len(leaders(r[j])) if k in leaders(r[j]) else 0)
                    for r in samples
                )
                / draws
            )
    return dict(
        cell,
        bootstrap_draws=draws,
        tau_ci95=summary([r[4] for r in samples]),
        tau_defined=sum(r[4] is not None for r in samples),
        disjoint_leaders_share=sum(
            leaders(r[0]).isdisjoint(leaders(r[1])) for r in samples
        )
        / draws,
    )


def crossfit(test, candidates, seed):
    # Same deterministic outcome-stratified halves across all monitors.
    folds = [[], []]
    for y in (0, 1):
        indices = [i for i, e in enumerate(test) if e["y"] == y]
        if len(indices) < 2:
            return {"reason": "Need two TEST episodes per outcome for two folds"}

        def key(i):
            e = test[i]
            return hashlib.sha256(f'{seed}|{e["task"]}|{e["eid"]}'.encode()).digest()

        for j, i in enumerate(sorted(indices, key=key)):
            folds[j % 2].append(i)
    H = max(e["n"] for e in test)
    if H < 2:
        return {"reason": "TWA requires horizon > 1"}

    def twa(ids, arm):
        def credit(i):
            a = arm[i]
            if test[i]["y"]:
                return 0 if a is None else 1 - a / (H - 1)
            return int(a is None)

        scores = [[credit(i) for i in ids if test[i]["y"] == y] for y in (0, 1)]
        return sum(sum(s) / len(s) for s in scores) / 2

    def choose(ids):
        return max(sorted(candidates), key=lambda k: twa(ids, candidates[k]))

    reused = choose(folds[0] + folds[1])
    records = []
    for j, held in enumerate(folds):
        selected = choose(folds[1 - j])
        records.append(
            dict(
                held_fold=j,
                n=len(held),
                selected=selected,
                held_twa=twa(held, candidates[selected]),
                reused_twa=twa(held, candidates[reused]),
            )
        )
    held = sum(r["held_twa"] for r in records) / 2
    reuse = sum(r["reused_twa"] for r in records) / 2
    return dict(
        folds=records,
        reused_setting=reused,
        held_twa=held,
        reused_twa=reuse,
        sensitivity=held - reuse,
    )


def benchmark(tasks, streams, plan, landmarks, draws, seed):
    if not isinstance(plan, dict) or len(plan) < 2:
        raise ValueError("Provide at least two named monitor profiles")
    result = {}
    for task, episodes in tasks.items():
        test = [e for e in episodes if e["split"] == "TEST"]
        cal = [e for e in episodes if e["split"] == "CAL" and not e["y"]]
        if not test:
            raise ValueError("Missing TEST")
        fitted = {}
        alarms = {}
        for name, spec in sorted(plan.items()):
            if (
                not isinstance(spec, dict)
                or not name.isprintable()
                or not name.strip()
                or len(name) > 32
                or set(spec) != {"primary", "settings"}
            ):
                raise ValueError("Invalid profile name or specification")
            settings = spec["settings"]
            if not isinstance(settings, dict) or spec["primary"] not in settings:
                raise ValueError("Preselect a primary setting")
            candidates = {}
            clocks = {}
            cuts = {}
            for k, cfg in sorted(settings.items()):
                if cfg["stream"] not in streams:
                    raise ValueError(f"Unknown score stream for {name}")
                candidates[k], s = replay(cal, test, cfg)
                clocks[k], c = replay(cal, test, cfg, clock=True)
                cuts[k] = {"signal": s, "clock": c}
            primary = spec["primary"]
            alarms[name] = (candidates[primary], clocks[primary])
            fitted[name] = dict(
                thresholds=cuts,
                primary=primary,
                a3=crossfit(test, candidates, seed)
                if len(settings) > 1
                else {"reason": "Single setting"},
                clock_a3=crossfit(test, clocks, seed)
                if len(settings) > 1
                else {"reason": "Single setting"},
            )
        h = max(e["n"] for e in test)
        result[task] = dict(
            horizon=h,
            late_test_updates=sum(e["late"] for e in test),
            cal_success=len(cal),
            ceiling=ceiling(test),
            profiles=fitted,
            full=compare(test, alarms, None, draws, seed),
            landmarks={
                str(f): compare(test, alarms, math.floor(f * h), draws, seed)
                for f in landmarks
            },
        )
    return result
