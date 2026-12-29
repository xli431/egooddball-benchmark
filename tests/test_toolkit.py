# SPDX-License-Identifier: Apache-2.0
import csv
import io
import json
import tempfile
import unittest
from itertools import product
from pathlib import Path
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from egooddball.__main__ import main
from egooddball.core import audit, ceiling, interval
from egooddball.records import read


class Toolkit(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.demo = Path("egooddball/demo.csv")
        with self.demo.open() as f:
            self.rows = list(csv.DictReader(f))

    def run_cli(self, *args):
        with patch("sys.argv", ["egooddball", *map(str, args)]), redirect_stdout(
            io.StringIO()
        ), redirect_stderr(io.StringIO()):
            main()

    def data(self, rows):
        f = self.base / "records.jsonl"
        f.write_text("".join(json.dumps(r) + "\n" for r in rows))
        return read(f)

    def test_exhaustive_ceiling_with_ties(self):
        for lengths in product(range(1, 5), repeat=4):
            eps = [dict(n=n, y=i % 2) for i, n in enumerate(lengths)]
            truth = max(sum((e["n"] > t) == e["y"] for e in eps) / 4 for t in range(5))
            self.assertEqual(ceiling(eps), truth)

    def test_demo_and_nonoverwrite(self):
        dest = self.base / "results"
        self.run_cli("demo", "--output", dest)
        summary = json.loads((dest / "audit_summary.json").read_text())
        self.assertTrue(summary["synthetic"])
        r = summary["tasks"]["toy_grasp"]
        self.assertEqual(r["full"]["metrics"]["clock"]["bacc"], 1)
        self.assertAlmostEqual(r["full"]["metrics"]["clock"]["twa"], 2 / 3)
        self.assertEqual(r["landmarks"]["0.5"]["metrics"]["score"]["bacc"], 0.8)
        self.assertEqual(r["landmarks"]["0.75"]["metrics"], {})
        with self.assertRaises(SystemExit):
            self.run_cli("demo", "--output", dest)

    def test_invalid(self):
        for mod in [
            dict(length="0"),
            dict(failure="2"),
            dict(split="TEST"),
            dict(task=""),
            dict(score="NaN"),
            dict(available_step="-1"),
            dict(observed_step="1"),
        ]:
            with self.subTest(mod=mod), self.assertRaises(ValueError):
                self.data([self.rows[0], dict(self.rows[0], **mod)])

    def test_metadata(self):
        data = [dict(id=str(i), task="a", length=4, failure=i) for i in (0, 1)]
        self.assertEqual(audit(*self.data(data))["a"]["ceiling"], 0.5)
        self.assertIsNone(audit(*self.data(data[:1]))["a"]["ceiling"])

    def test_fixed_cadence(self):
        data = [
            dict(
                id=str(i),
                task="a",
                split="CAL" if i < 2 else "TEST",
                length=n,
                failure=int(i == 3),
            )
            for i, n in enumerate([5, 9, 5, 13])
        ]
        r = audit(*self.data(data), stride=4, method="linear")["a"]
        self.assertAlmostEqual(r["thresholds"]["clock"], 7.8)
        self.assertEqual(r["clock_alarm_step"], 8)
        self.assertAlmostEqual(r["full"]["metrics"]["clock"]["twa"], 2 / 3)

    def test_arrival_boundary_and_missing(self):
        for a, expected in [(4, 1), (5, 0.5), (10, 0.5)]:
            rows = [
                dict(r, score=1, available_step=a) if r["failure"] == "1" else dict(r, score=0)
                for r in self.rows
                if r["failure"] == "0" or r["observed_step"] == "0"
            ]
            r = audit(*self.data(rows), draws=0)["toy_grasp"]
            self.assertEqual(
                r["landmarks"]["0.5"]["metrics"]["score"]["bacc"], expected
            )
            if a == 10:
                self.assertEqual(r["full"]["no_score_yet"], 5)

    def test_dev_only_choice(self):
        rows = [
            dict(
                id=str(i),
                task="a",
                split=split,
                failure=y,
                length=2,
                observed_step=0,
                available_step=0,
                score_a=int(split == "TEST" and y),
                score_b=int(split == "DEV" and y),
            )
            for i, (split, y) in enumerate(
                [("CAL", 0), ("DEV", 0), ("DEV", 1), ("TEST", 0), ("TEST", 1)]
            )
        ]
        r = audit(*self.data(rows))["a"]
        self.assertEqual(r["dev_choice"], "score_b")
        self.assertEqual(r["full"]["metrics"]["score_b"]["bacc"], 0.5)

    def test_paired_interval(self):
        group = [dict(y=i % 2) for i in range(10)]
        self.assertEqual(interval(group, [0] * 10, 100, 42), [0, 0])
        self.assertIsNone(interval(group[:-1], [0] * 9, 100, 42))

    def test_formats(self):
        expected = read(self.demo)
        self.assertEqual(self.data(self.rows), expected)
        self.assertEqual(read("quick_audit/synthetic.json"), expected)

    def test_parquet(self):
        try:
            import pyarrow as pa
            import pyarrow.parquet as pq
        except ImportError:
            self.skipTest("Optional Parquet dependencies missing")
        f = self.base / "data.parquet"
        pq.write_table(pa.Table.from_pylist(self.rows), f)
        self.assertEqual(read(f), read(self.demo))

    def test_order_and_escaping(self):
        for direction, rows in enumerate((self.rows, self.rows[::-1])):
            self.data([dict(r, task="<script>_&") for r in rows])
            dest = self.base / str(direction)
            self.run_cli(
                "audit",
                "--input",
                self.base / "records.jsonl",
                "--output",
                dest,
                "--synthetic",
            )
            self.assertNotIn("<script>", (dest / "audit_report.html").read_text())
            self.assertIn(r"\_\&", (dest / "paper_table.tex").read_text())
            tasks = json.loads((dest / "audit_summary.json").read_text())["tasks"]
            if direction:
                self.assertEqual(previous, tasks)
            previous = tasks
