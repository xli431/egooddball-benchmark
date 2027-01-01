# SPDX-License-Identifier: Apache-2.0
"""Opt-in capture for LeRobot simulation. No persistent package modifications."""
from contextlib import contextmanager
from contextvars import ContextVar
from functools import wraps


def lengths_from_done(batch):
    """Number of executed steps through first done, ignoring batched padding."""
    lengths = []
    for row in batch:
        if not row or any(type(v) is not bool for v in row) or True not in row:
            raise ValueError("Expected boolean done flags with a terminal step per episode")
        lengths.append(row.index(True) + 1)
    if not lengths:
        raise ValueError("Empty LeRobot rollout batch")
    return lengths


@contextmanager
def capture(module):
    if not all(callable(getattr(module, k, None)) for k in ("eval_policy", "rollout", "main")):
        raise RuntimeError("Unsupported LeRobot evaluator. Use measured lengths.csv instead.")
    policy, rollout = module.eval_policy, module.rollout
    active = ContextVar("egooddball_batches", default=None)

    @wraps(rollout)
    def measured(*args, **kwargs):
        result = rollout(*args, **kwargs)
        batches = active.get()
        if batches is not None:
            batches.append(lengths_from_done(result["done"].tolist()))
        return result

    @wraps(policy)
    def evaluated(*args, **kwargs):
        batches = []
        token = active.set(batches)
        try:
            result = policy(*args, **kwargs)
        finally:
            active.reset(token)
        episodes = result["per_episode"]
        lengths = [n for batch in batches for n in batch]
        if not batches or not len(lengths)-len(batches[-1]) < len(episodes) <= len(lengths):
            raise ValueError("Cannot align completed batches with LeRobot episodes")
        for i, episode in enumerate(episodes):
            if episode["episode_ix"] != i or episode.get("length", lengths[i]) != lengths[i]:
                raise ValueError("Episode order or length mismatch")
        for episode, length in zip(episodes, lengths):
            episode["length"] = length
        return result

    module.eval_policy, module.rollout = evaluated, measured
    try:
        yield
    finally:
        module.eval_policy, module.rollout = policy, rollout


def main():
    try:
        from lerobot.scripts import lerobot_eval
    except ImportError as exc:
        raise SystemExit(f"Run inside your configured LeRobot simulation environment. {exc}")
    with capture(lerobot_eval):
        return lerobot_eval.main()
