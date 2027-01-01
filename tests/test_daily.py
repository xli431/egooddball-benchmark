# SPDX-License-Identifier: Apache-2.0
import io
import json
import shutil
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from egooddball.__main__ import main
from egooddball.capture import capture, lengths_from_done


class Daily(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "run"
        shutil.copytree("examples/review", self.root)
        self.out = self.root / "egooddball-report"

    def call(self, *args):
        with patch.object(sys, "argv", ["egooddball", "audit", str(self.root), *args]), \
                redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            main()

    def test_lerobot(self):
        (self.root / "reference.csv").rename(self.root / "scores.csv")
        self.call("--require-metrics")
        report = json.loads((self.out / "audit_summary.json").read_text())
        self.assertEqual(report["pipeline"], "paired-grid-max-strict")
        self.assertEqual(report["tasks"]["toy/0"]["full"]["metrics"]["score_reference"]["ci95"], [0, 0])
        for name in ["task-1-margin.svg", "task-1-rank-L4.svg"]:
            ET.parse(self.out / name)
        self.call()
        self.assertEqual((self.out / "audit_summary.json").read_bytes(),
                         (self.root / "egooddball-report-2/audit_summary.json").read_bytes())
        (self.root / "candidate.csv").rename(self.root / "updates.csv")
        with self.assertRaises(SystemExit):
            self.call()

    def test_template_fails_ci(self):
        (self.root / "lengths.csv").unlink()
        with self.assertRaises(SystemExit):
            self.call("--require-metrics")
        self.assertTrue((self.out / "lengths.csv").exists())
        self.assertFalse((self.out / "audit_summary.json").exists())

    def test_optional_capture(self):
        batches = iter([[[True, True], [False, True]], [[False, False, True], [True, True, True]]])
        module = SimpleNamespace(main=lambda: None)
        def rollout():
            return {"done": SimpleNamespace(tolist=lambda: next(batches))}
        def policy():
            module.rollout()
            module.rollout()
            return {"per_episode": [dict(episode_ix=i, success=i==0) for i in range(3)]}
        module.rollout, module.eval_policy = rollout, policy
        with capture(module):
            measured = module.eval_policy()
        self.assertIs(module.rollout, rollout)
        self.assertIs(module.eval_policy, policy)
        self.assertEqual([e["length"] for e in measured["per_episode"]], [1,2,3])
        info = dict(synthetic=True, per_task=[dict(task_group="sim",task_id=0,metrics=measured)])
        (self.root/"eval_info.json").write_text(json.dumps(info))
        (self.root/"lengths.csv").unlink()
        self.call("--require-metrics")
        report = json.loads((self.out / "audit_summary.json").read_text())
        self.assertEqual(report["tasks"]["sim/0"]["ceiling"], 1)
        self.assertEqual(report["pipeline"], "length-only")

    def test_invalid_done(self):
        for batch in [[], [[]], [[0,1]], [[False,False]]]:
            with self.assertRaises(ValueError):
                lengths_from_done(batch)

    def test_cleanup(self):
        module = SimpleNamespace(main=lambda: None, rollout=lambda: None,
                                 eval_policy=lambda: {"per_episode":[]})
        original = module.eval_policy
        with self.assertRaises(ValueError), capture(module):
            module.eval_policy()
        self.assertIs(original,module.eval_policy)
