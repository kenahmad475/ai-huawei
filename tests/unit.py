import sys, json, tempfile, unittest, os, time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app import core
class Core(unittest.TestCase):
    def test_csv(self):
        r=core.csv_stats('a,b\n1,x\n3,y\n, y\n');self.assertEqual(r['numeric']['a']['mean'],2);self.assertEqual(r['missing']['a'],1)
    def test_csv_reject(self):
        for s in ['a,a\n1,2','a,b\n1','']:
            with self.assertRaises(ValueError):core.csv_stats(s)
    def test_retrieval(self):self.assertEqual(core.retrieve('retrieval augmented generation RAG')['matches'][0]['id'],'KB-03')
    def test_plan(self):
        self.assertEqual(core.validate_plan('{"agents":["cloud","data"]}'),['cloud','data'])
        for x in ['{}','{"agents":["shell"]}','{"agents":["cloud","cloud"]}','{"agents":[{}]}','nope']:
            with self.assertRaises(ValueError):core.validate_plan(x)
    def test_tools_denied(self):
        with self.assertRaises(ValueError):core.tool('shell','anything','')
    def test_no_snapshot(self):
        old=core.SNAPSHOT;core.SNAPSHOT=Path('/definitely-not-existing');self.assertIn('warning',core.read_snapshot());core.SNAPSHOT=old
    def test_sample(self):
        d=core.csv_stats((core.ROOT/'data/ecs_sample.csv').read_text());self.assertEqual(d['rows'],7);self.assertEqual(d['numeric']['cpu_percent']['max'],90)
if __name__=='__main__':unittest.main(verbosity=2)
