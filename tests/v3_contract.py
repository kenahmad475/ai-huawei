"""V3 static and deterministic regression checks (no Docker or live inference)."""
import re,sys,unittest,csv,os
from pathlib import Path
from html.parser import HTMLParser
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app import core,rag
ROOT=Path(__file__).resolve().parents[1]
class HTML(HTMLParser):
    def __init__(self):super().__init__();self.ids=[];self.tabs=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if 'id' in a:self.ids.append(a['id'])
        if 'data-tab' in a:self.tabs.append(a['data-tab'])
class V3(unittest.TestCase):
    def test_dom_contract(self):
        p=HTML();p.feed((ROOT/'app/static/index.html').read_text());js=(ROOT/'app/static/ui.js').read_text()
        self.assertEqual(len(p.ids),len(set(p.ids)));self.assertEqual(len(p.tabs),6)
        self.assertFalse(set(re.findall(r"\$\('([^']+)'\)",js))-set(p.ids))
        for t in p.tabs:self.assertIn('tab-'+t,p.ids)
    def test_csv_sum(self):
        r=core.csv_stats((ROOT/'data/ecs_sample.csv').read_text())
        self.assertEqual(r['numeric']['errors']['sum'],30)
        self.assertEqual(r['numeric']['cpu_percent']['mean'],56.1429)
    def test_no_csv_routing_tools(self):
        self.assertNotIn('data',core.tool_only_plan('analyze dataset',False))
        self.assertIn('data',core.tool_only_plan('analyze dataset',True))
    def test_defaults(self):
        e=(ROOT/'.env.example').read_text();d=(ROOT/'deploy.sh').read_text()
        for s in ['MODEL_TIMEOUT=240','TASK_TIMEOUT=1800','MODEL_MAX_TOKENS=160','TASK_CONCURRENCY=1']:self.assertIn(s,e)
        self.assertNotIn('ollama run',d);self.assertIn('/api/generate',d);self.assertIn('exec </dev/null',d)
    def test_scope_filter(self):
        calls=[]
        with patch.object(rag,'MODE','semantic'),patch.object(rag,'embed',return_value=[[1]*768]),patch.object(rag,'ensure'),patch.object(rag,'request',side_effect=lambda m,u,b:calls.append(b) or {'result':{'points':[]}}):rag.search('test','s1')
        f=calls[0]['filter'];self.assertEqual(f['must'][1]['should'][1]['match']['value'],'session:s1')
if __name__=='__main__':unittest.main(verbosity=2)
