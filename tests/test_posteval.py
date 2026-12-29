# SPDX-License-Identifier: Apache-2.0
import json
from pathlib import Path
import tempfile
import unittest
from contextlib import redirect_stdout
import io
from unittest.mock import patch
from egooddball.__main__ import main
from egooddball.posteval import load_eval, residual, outcomes
from examples.posteval.generate import generate


class Evaluation(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        generate(self.root)
        self.path = self.root / "eval_info.json"
        self.lengths = self.root / "lengths.csv"
        self.latent = self.root / "latent.jsonl"
        self.row = json.loads(self.latent.read_text().splitlines()[0])

    def cli(self, *more):
        with patch(
            "sys.argv",
            [
                "egooddball",
                "audit",
                "--input",
                str(self.root),
                "--output",
                str(self.root / "out"),
                *map(str, more),
            ],
        ), redirect_stdout(io.StringIO()):
            main()

    def test_template(self):
        self.cli()
        self.assertEqual(
            len((self.root / "out/lengths.csv").read_text().splitlines()), 21
        )
        self.assertFalse((self.root / "out/audit_summary.json").exists())

    def test_lengths(self):
        self.cli("--lengths", self.lengths)
        r = json.loads((self.root / "out/audit_summary.json").read_text())
        self.assertEqual(r["tasks"]["toy/0"]["ceiling"], 1)
        self.assertTrue(r["synthetic"])

    def test_arrival(self):
        self.cli("--lengths", self.lengths, "--latent", self.latent)
        r = json.loads((self.root / "out/audit_summary.json").read_text())
        self.assertEqual(r["evaluation"]["horizon"], 2)
        t = r["tasks"]["toy/0"]
        self.assertGreater(t["late_test_rows"], 0)
        self.assertEqual(
            t["landmarks"]["0.25"]["metrics"]["score_residual"]["bacc"], 0.5
        )
        self.assertGreater(t["full"]["metrics"]["score_residual"]["bacc"], 0.5)

    def test_guard(self):
        for override in [
            dict(available_step=1),
            dict(target_ready=1),
            dict(prediction_ready=5),
            dict(observed=[0]),
            dict(predicted=[float("nan"), 1]),
        ]:
            with self.assertRaises(ValueError):
                residual(dict(self.row, **override), {})
        with self.assertRaises(ValueError):
            residual(self.row, dict(horizon=3))

    def test_join(self):
        self.lengths.write_text(
            self.lengths.read_text().replace("toy,0,0,100", "toy,0,0,900")
        )
        with self.assertRaises(ValueError):
            load_eval(self.path, self.lengths, None, None)

    def test_aggregate(self):
        with self.assertRaises(ValueError):
            outcomes(dict(per_task=[dict(metrics=dict(successes=[True]))]))

    def test_inline(self):
        d = json.loads(self.path.read_text())
        for e in d["per_task"][0]["metrics"]["per_episode"]:
            e["length"] = 6
        self.path.write_text(json.dumps(d))
        self.cli()
        self.assertEqual(
            json.loads((self.root / "out/audit_summary.json").read_text())["tasks"][
                "toy/0"
            ]["ceiling"],
            0.5,
        )
