import unittest
from egooddball import suites as s


class OfflineReplays(unittest.TestCase):
    def test_ties(self):
        r=s.metrics([0,1],[1,1],[0,0])
        self.assertEqual((r['auroc'],r['ap'],r['bacc']),(.5,.5,.5))
        self.assertIsNone(s.metrics([1],[0],[0]))

    def test_ur3(self):
        a=s.ur3()
        self.assertEqual(len({r['cycle'] for r in s.load('ur3')}),36)
        r=a['grip_lost']['physical_multimodal']
        self.assertEqual((r['positive'],r['missed'],r['n']),(54,9,1137))
        self.assertAlmostEqual(r['auroc'],.7291388803392498)
        self.assertEqual(a['Robot_ProtectiveStop']['tool_current']['fpr'],1)
        self.assertEqual(a['Robot_ProtectiveStop']['physical_multimodal']['n'],1129)

    def test_paired(self):
        a=s.paired()
        self.assertEqual((a['ACT'],a['Diffusion'],a['ACT_only'],a['Diffusion_only']),(3,8,1,6))

    def test_missing_calls_or_split(self):
        rows=s.load('pusht')
        for field,value in [('samples','1:2'),('split','TEST'),('seed','0')]:
            with self.assertRaises(ValueError):
                list(s.parse([dict(rows[0],**{field:value})]+rows[1:],713000,96,256))

    def test_pusht(self):
        for name,n in [('pusht',160),('replication',640)]:
            r=s.push(name)
            self.assertEqual(r['windows']['full']['Clock']['n'],n)
            self.assertEqual(r['windows']['unfinished50']['Clock']['auroc'],.5)
            self.assertEqual(r['windows']['before50']['Clock']['n'],n)

    def test_report_exports(self):
        from xml.etree import ElementTree
        report=s.run('ur3')
        files=s.render_report(report)
        ElementTree.fromstring(files['metrics.svg'])
        self.assertEqual(files['table.tex'].count(r'grip\_lost'),3)
        self.assertNotIn('pilot/',files['metrics.svg'])
