# SPDX-License-Identifier: Apache-2.0
import json
import tempfile
import unittest
from pathlib import Path
from egooddball.lerobot import load
from egooddball.benchmark import benchmark, crossfit, ranks, tau
from egooddball.page import render
from egooddball.profiles import replay
from egooddball.robomind import inventory, matched, stats, DATASET


class Comparison(unittest.TestCase):
    def setUp(self):
        root = Path("examples/lerobot")
        self.data = load(
            root, root / "outcomes.csv", Path("examples/benchmark/scores.csv")
        )[2]
        self.plan = json.loads(Path("examples/benchmark/profiles.json").read_text())

    def run_example(self):
        return benchmark(*self.data, self.plan, [0.25, 0.75], 80, 42)

    def test_replay(self):
        e = dict(n=2, events=[(0, 0, {"score": 1}), (1, 1, {"score": 1})])
        for style in ("fiper_tvt", "fiper_ct", "sentinel_t_iid", "sentinel_ep_iid_cum"):
            cfg = dict(rule=style, stream="score", q=0.95)
            self.assertEqual(
                replay([e], [e], cfg)[0], [None if style.startswith("fiper") else 0]
            )
        delayed = dict(n=2, events=[(1, 0, {"score": 2})])
        self.assertEqual(replay([e], [delayed], cfg)[0], [1])
        with self.assertRaises(ValueError):
            replay([e], [delayed], dict(cfg, rule="fiper_ct"))

    def test_ranking(self):
        r = self.run_example()["toy_grasp"]
        self.assertEqual(r["full"]["methods"]["Timer"]["delta_rank"], 2.5)
        self.assertEqual(r["full"]["methods"]["Early cue"]["delta_rank"], 1)
        self.assertIn("reason", r["landmarks"]["0.75"])
        self.assertIsNone(tau(dict(a=1, b=1), dict(a=2, b=1)))
        self.assertEqual(ranks({"a": 2, "b": 2}), {"a": 1.5, "b": 1.5})
        self.assertAlmostEqual(
            sum(m["rank_top_share"] for m in r["full"]["methods"].values()), 1
        )

    def test_a3(self):
        test = [dict(y=i // 2, n=10, task="a", eid=str(i)) for i in range(4)]
        r = crossfit(test, {"a": [None, None, 0, None], "b": [None, None, None, 0]}, 42)
        self.assertEqual(r["held_twa"], 0.5)
        self.assertEqual(r["reused_twa"], 0.75)
        self.assertEqual(r["reused_setting"], "a")
        self.assertIn("reason", crossfit(test[:3], {}, 42))

    def test_repeat(self):
        with tempfile.TemporaryDirectory() as tmp:
            for d in ("a", "b"):
                p = Path(tmp) / d
                p.mkdir()
                render(
                    p,
                    dict(
                        tasks=self.run_example(),
                        version="dev",
                        synthetic=True,
                        seed=42,
                        draws=80,
                    ),
                )
            for file in ("index.html", "ranking.svg", "benchmark.json"):
                self.assertEqual(
                    (p / file).read_bytes(), (p.parent / "a" / file).read_bytes()
                )

    def test_local_pairs(self):
        try:
            import h5py
        except ImportError:
            self.skipTest("Requires HDF5")
        path = "failure_data/task/失败放置/a/data/trajectory.hdf5"
        records = inventory(
            dict(id=DATASET, sha="mock", siblings=[dict(rfilename=path)])
        )
        f = dict(
            next(iter(records.values())),
            reviewed="yes",
            outcome="failure",
            operator="a",
            batch="b",
            date="d",
            pair="1",
            dataset="joint",
        )
        s = dict(f, file="success.h5", category="success", outcome="success")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for r, n in [(s, 3), (f, 6)]:
                (root / r["file"]).parent.mkdir(parents=True, exist_ok=True)
                with h5py.File(root / r["file"], "w") as h:
                    h.create_dataset("joint", (n, 6))
            self.assertEqual(
                stats(matched([s, f], records, root)["task"])["length_auroc"], 1
            )
            with self.assertRaises(ValueError):
                matched([dict(s, batch="x"), f], records, root)
