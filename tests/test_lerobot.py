# SPDX-License-Identifier: Apache-2.0
import csv
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from egooddball.core import audit
from egooddball.records import read
from egooddball.lerobot import inventory, write_inventory, load


class Adapter(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        shutil.copytree("examples/lerobot", self.root, dirs_exist_ok=True)
        self.labels = self.root / "outcomes.csv"
        self.scores = self.root / "scores.csv"
        self.info = self.root / "meta/info.json"
        self.log = self.root / "meta/episodes.jsonl"

    def test_inventory_only(self):
        entries, m, data = load(self.root, None, None)
        self.assertIsNone(data)
        write_inventory(self.root, entries, dict(m, synthetic=True))
        self.assertIn("Outcomes needed", (self.root / "inventory.html").read_text())
        with self.labels.open() as f:
            self.assertTrue(
                all(not r["failure"] and not r["split"] for r in csv.DictReader(f))
            )
        with self.assertRaisesRegex(ValueError, "explicit"):
            load(self.root, self.labels, None)

    def test_formats_match(self):
        result = load(self.root, self.labels, self.scores)[2]
        self.assertEqual(audit(*result), audit(*read("egooddball/demo.csv")))
        self.assertEqual(
            audit(*load(self.root, self.labels, None)[2])["toy_grasp"]["ceiling"], 1
        )

    def test_bad_labels(self):
        lines = self.labels.read_text().splitlines()
        for data in [
            lines[:-1],
            lines + lines[1:2],
            lines + ["888,TEST,1"],
            [lines[0], "0,TEST,timeout"],
        ]:
            self.labels.write_text("\n".join(data))
            with self.assertRaises(ValueError):
                load(self.root, self.labels, None)

    def test_wrong_snapshot(self):
        self.labels.write_text(
            "episode_index,split,failure,metadata_sha256\n0,CAL,0,wrong"
        )
        with self.assertRaisesRegex(ValueError, "fingerprint"):
            load(self.root, self.labels, None)

    def test_score_alignment(self):
        lines = self.scores.read_text().splitlines()
        for data in [
            lines[:2],
            lines + ["0,3,3,1"],
            lines + ["900,0,0,0"],
            lines + [lines[1]],
        ]:
            self.scores.write_text("\n".join(data))
            with self.assertRaises(ValueError):
                load(self.root, self.labels, self.scores)

    def test_bad_info(self):
        info = json.loads(self.info.read_text())
        for change in [
            dict(total_frames=1),
            dict(total_episodes=1),
            dict(fps=0),
            dict(codebase_version="v4.0"),
        ]:
            self.info.write_text(json.dumps(dict(info, **change)))
            with self.assertRaises(ValueError):
                inventory(self.root)

    def test_multiple_tasks(self):
        self.log.write_text(self.log.read_text().replace('["toy_grasp"]', '["a", "b"]'))
        with self.assertRaisesRegex(ValueError, "declared task"):
            load(self.root, self.labels, None)
        self.labels.write_text(
            "\n".join(
                x + (",task" if not i else ",b")
                for i, x in enumerate(self.labels.read_text().splitlines())
            )
        )
        self.assertEqual(list(load(self.root, self.labels, None)[2][0]), ["b"])

    def test_v3_shards(self):
        try:
            import pyarrow as pa
            import pyarrow.parquet as pq
        except ImportError:
            self.skipTest("PyArrow missing")
        self.info.write_text(self.info.read_text().replace("v2.1", "v3.0"))
        self.log.unlink()
        with self.assertRaisesRegex(ValueError, "No episode shards"):
            inventory(self.root)
        offset = 0
        for i, ep in enumerate(inventory(Path("examples/lerobot"))[0].values()):
            path = self.root / f"meta/episodes/chunk-{i//10:03}/file-{i%10:03}.parquet"
            path.parent.mkdir(exist_ok=True, parents=True)
            row = dict(
                ep,
                episode_index=i,
                dataset_from_index=offset,
                dataset_to_index=offset + ep["length"],
            )
            pq.write_table(pa.Table.from_pylist([row]), path)
            offset += ep["length"]
        self.test_formats_match()
        row["dataset_from_index"] += 1
        pq.write_table(pa.Table.from_pylist([row]), path)
        with self.assertRaisesRegex(ValueError, "offsets"):
            inventory(self.root)
