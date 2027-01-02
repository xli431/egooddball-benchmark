import unittest
from protocols import score_pusht as p


class ScoreInput(unittest.TestCase):
    def test_invalid_calls(self):
        fixture = {17: ("TEST", 9, 0, [(0, 1., 2.)])}
        for row in ["", "17,0,1,0", "17,0,0,nan", "18,0,0,0", "17,0,0,2\n17,0,0,3"]:
            with self.assertRaises(ValueError):
                p.read_scores(("seed,step,available,risk\n"+row).splitlines(), fixture)

    def test_command_gap(self):
        rows = p.cohort("replication")
        lines = ["seed,step,available,risk"]
        for seed, (_, _, _, seq) in rows.items():
            lines.extend(f"{seed},{t},{t},{gap}" for t, gap, _ in seq)
        actual = p.compare(rows, p.read_scores(lines, rows))
        expected = p.s.push("replication")["windows"]
        for window, methods in expected.items():
            for key, m in [("candidate","Command gap"), ("clock","Clock")]:
                for field, value in methods[m].items():
                    self.assertEqual(actual[window][key][field], value)
