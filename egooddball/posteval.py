# SPDX-License-Identifier: Apache-2.0
"""Join LeRobot per-task evaluation logs to measured exposures and optional updates."""
import csv
import json
import math
from .records import integer, read_rows, rows
from .lerobot import digest

FIELDS = ["task_group", "task_id", "episode_ix", "seed", "length", "split"]


def key(r):
    g = r["task_group"]
    if not isinstance(g, str) or not g.strip() or not g.isprintable():
        raise ValueError("Invalid task group")
    t, i = integer(r["task_id"]), integer(r["episode_ix"])
    if min(t, i) < 0:
        raise ValueError("Negative task or episode index")
    return g, t, i


def outcomes(info):
    if not isinstance(info.get("per_task"), list):
        raise ValueError("Expected per_task list")
    episodes = {}
    for task in info.get("per_task", []):
        m = task["metrics"]
        if not isinstance(m, dict):
            raise ValueError("Expected metrics object")
        entries = m.get("per_episode")
        if not isinstance(entries, list) or not entries:
            raise ValueError(
                "Need per_task.metrics.per_episode. Aggregates cannot recover exposure."
            )
        for e in entries:
            k = key(
                dict(
                    task_group=task["task_group"],
                    task_id=task["task_id"],
                    episode_ix=e["episode_ix"],
                )
            )
            if k in episodes or type(e["success"]) is not bool:
                raise ValueError("Duplicate episode or invalid success")
            seed = e.get("seed")
            episodes[k] = dict(
                seed="" if seed is None else str(integer(seed)),
                failure=int(not e["success"]),
                length=e.get("length"),
            )
    if not episodes:
        raise ValueError("Missing per-task episode records")
    return episodes


def template(path, episodes):
    with path.open("w", encoding="utf8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(FIELDS)
        for k, e in sorted(episodes.items()):
            w.writerow([*k, e["seed"], e["length"], "TEST"])


def checked(r, eps):
    k = key(r)
    seed = r.get("seed")
    if k not in eps or ("" if seed is None else str(seed)) != eps[k]["seed"]:
        raise ValueError("Unknown episode or seed mismatch")
    return k


def residual(r, meta):
    start, target, pred, enc, ready = [
        integer(r[x])
        for x in (
            "source_step",
            "target_step",
            "prediction_ready",
            "target_ready",
            "available_step",
        )
    ]
    if not (0 <= start < target <= enc <= ready and start <= pred <= ready):
        raise ValueError("Invalid forecast or premature residual")
    a, b = r["predicted"], r["observed"]
    if not all(
        isinstance(x, list)
        and x
        and all(type(v) in (float, int) and math.isfinite(v) for v in x)
        for x in (a, b)
    ):
        raise ValueError("Expected finite latent vectors")
    for name, value in [
        ("horizon", target - start),
        ("dimension", len(a)),
        ("dimension", len(b)),
    ]:
        if meta.setdefault(name, value) != value:
            raise ValueError("Mixed forecast horizons or vector dimensions")
    return dict(
        observed_step=target,
        available_step=ready,
        score_residual=math.fsum((x - y) ** 2 for x, y in zip(a, b)) / len(a),
    )


def load_eval(path, lengths, scores, latent):
    info = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(info, dict):
        raise ValueError("Expected eval_info.json object")
    eps = outcomes(info)
    meta = dict(
        eval_sha256=digest(path),
        episodes=len(eps),
        synthetic=info.get("synthetic") is True,
    )
    if lengths:
        meta["lengths_sha256"] = digest(lengths)
        seen = set()
        for r in rows(lengths):
            k = checked(r, eps)
            n = integer(r["length"])
            if k in seen or (
                eps[k]["length"] is not None and n != integer(eps[k]["length"])
            ):
                raise ValueError("Duplicate or conflicting length")
            seen.add(k)
            eps[k].update(length=n, split=r["split"])
        if seen != set(eps):
            raise ValueError("Incomplete lengths")
    elif any(e["length"] is None for e in eps.values()):
        if scores or latent:
            raise ValueError("Provide measured --lengths before scoring")
        return eps, meta, None
    base = {
        k: dict(
            id=json.dumps(k),
            task=f"{k[0]}/{k[1]}",
            length=e["length"],
            failure=e["failure"],
            split=e.get("split", "TEST"),
        )
        for k, e in eps.items()
    }
    source = scores or latent
    if not source:
        return eps, meta, read_rows(base.values())
    if not lengths:
        raise ValueError("Provide --lengths with explicit CAL/TEST splits")
    meta["updates_sha256"] = digest(source)

    def updates():
        seen = set()
        for r in rows(source):
            k = checked(r, eps)
            seen.add(k)
            if latent:
                u = residual(r, meta)
            else:
                u = dict(
                    observed_step=r["observed_step"], available_step=r["available_step"]
                )
            for name, v in r.items():
                if name == "score" or name.startswith("score_"):
                    if name in u:
                        raise ValueError("Reserved residual score column")
                    u[name] = v
            yield dict(base[k], **u)
        if seen != set(eps):
            raise ValueError("Missing updates for one or more episodes")

    return eps, meta, read_rows(updates())
