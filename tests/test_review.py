import json
import shutil
import tempfile
import unittest
from pathlib import Path
from egooddball.review import replay, line
from egooddball.admit import admit, append, fingerprint, WEB


class Review(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.root = Path(td.name) / "files"
        shutil.copytree(Path(__file__).resolve().parents[1] / "examples/review", self.root)

    def test_example(self):
        self.assertRaises(ValueError, replay, self.root)
        r = replay(self.root, True)
        self.assertEqual(r, replay(self.root, True))
        self.assertTrue(line(r).startswith("DEMO "))
        self.assertRaises(ValueError, admit, r, {}, {}, {})
        for m in r["result"]["full"]["metrics"].values():
            self.assertEqual(m["bacc"], 1)

    def test_invalid(self):
        p = self.root / "candidate.csv"
        raw = p.read_text()
        for s in [raw + raw.splitlines()[1], raw.replace("100,0,0,", "100,0,2,", 1),
                  raw.replace("score_candidate", "failure"), raw.rsplit("\n", 2)[0],
                  raw.replace("100,0,0,0", "100,0,0,nan", 1)]:
            p.write_text(s)
            self.assertRaises(ValueError, replay, self.root, True)

    def test_gate(self):
        # Isolated mocks exercise admission without creating any public entry.
        r = dict(replay(self.root, True), demo=False)
        def actor(i):
            return dict(type="User", id=i, login="xli431" if i == 3 else "test"+str(i))
        owner = actor(3)
        issue = dict(number=1, html_url=WEB+"/issues/1", title="[Monitor] fake",
                     state="open", user=actor(1), body="### Method and version\n\nfake\n"
                     "### Data and protocol\n\ndetails\n### Public immutable artifact record\n\n"
                     "https://example.org\n"+line(r)+"\n- [x] I can share these artifacts publicly")
        c = dict(id=4, html_url=issue["html_url"]+"#issuecomment-4", created_at="test",
                 user=actor(2), body="REPLAY "+line(r)+"\nPROTOCOL PASS "+fingerprint(issue)+
                 "\nEVIDENCE https://github.com/test/mock/blob/"+"a"*40+"/review.md")
        e = admit(r, issue, c, owner)
        self.assertEqual(append([], e), [e])
        self.assertRaises(ValueError, append, [e], e)
        for bad in [dict(c, user=actor(1)), dict(c, user=owner), dict(c, html_url="other"),
                    dict(c, body=c["body"].replace("PASS", "FAIL")), dict(c, body=c["body"].replace("a"*40, "main"))]:
            self.assertRaises(ValueError, admit, r, issue, bad, owner)
        self.assertRaises(ValueError, admit, r, dict(issue, body=issue["body"]+"!"), c, owner)
        self.assertRaises(ValueError, admit, dict(r, protocol="changed"), issue, c, owner)

    def test_evidence(self):
        from unittest.mock import patch
        from egooddball.admit import verify_evidence
        url = "https://github.com/test/repo/blob/" + "a"*40 + "/report.json"
        with patch("egooddball.admit.api", return_value={"visibility":"public"}), \
             patch("egooddball.admit.subprocess.check_output", return_value=b"{}\n"):
            verify_evidence(url, {})
            self.assertRaises(ValueError, verify_evidence, url, {"modified":True})
            self.assertRaises(ValueError, verify_evidence, url.replace("report.json","bad"), {})
