"""V2 protocol/validation tests; fake HTTP vector/inference responses, not AI quality tests."""
import sys,os,unittest,json,base64,subprocess,io
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app import rag,core
from pypdf import PdfWriter
class V2(unittest.TestCase):
    def test_mcp_stdio(self):
        messages=[{'id':1,'method':'initialize','params':{'protocolVersion':'2025-06-18','capabilities':{},'clientInfo':{'name':'test','version':'1'}}},{'method':'notifications/initialized'},{'id':2,'method':'tools/list'},{'id':3,'method':'tools/call','params':{'name':'analyze_csv','arguments':{'prompt':'Analyze CSV','csv_text':'x\n1\n3'}}},{'id':4,'method':'tools/call','params':{'name':'shell','arguments':{}}}]
        p=subprocess.run([sys.executable,'-m','app.mcp_server'],input=''.join(json.dumps(dict(m,jsonrpc='2.0'))+'\n' for m in messages),env=dict(os.environ,AGENT_ID='data',RAG_MODE='lexical'),capture_output=True,text=True,check=True,timeout=10)
        a=[json.loads(l) for l in p.stdout.splitlines()];self.assertEqual(a[0]['result']['protocolVersion'],'2025-06-18');self.assertEqual(a[1]['result']['tools'][0]['name'],'analyze_csv');self.assertEqual(json.loads(a[2]['result']['content'][0]['text'])['numeric']['x']['mean'],2);self.assertIn('error',a[3])
    def test_vector_contract(self):
        calls=[];v=[1.0]+[0.0]*767
        def req(method,url,body=None):
            calls.append((method,url,body))
            if url.endswith('/api/embed'):return {'embeddings':[v for _ in body['input']]}
            if url.endswith('/collections/'+rag.COL):return {'result':{'config':{'params':{'vectors':{'size':768}}}}}
            if '/points?wait=true' in url:return {'result':{'status':'completed'}}
            if url.endswith('/points/query'):return {'result':{'points':[{'payload':{'id':'KB-03','title':'RAG','text':'fixture','scope':'seed'},'score':0.9}]}}
            raise AssertionError(url)
        with patch.object(rag,'MODE','semantic'),patch.object(rag,'request',side_effect=req):
            self.assertEqual(rag.seed()['indexed'],9);d=rag.search('retrieval','student1');self.assertEqual(d['matches'][0]['id'],'KB-03')
        self.assertTrue(any(x[2] and x[2].get('input',[''])[0].startswith('search_document: ') for x in calls))
        q=calls[-1][2];self.assertEqual(q['limit'],3);self.assertIn('session:student1',json.dumps(q['filter']));self.assertIn('embedding_model',json.dumps(q['filter']))
    def test_text_ingestion_and_limits(self):
        b=base64.b64encode(('Example private knowledge. '*100).encode()).decode();d=rag.extract('example.txt',b);self.assertGreater(len(d),1);self.assertEqual(d,rag.extract('example.txt',b));self.assertTrue(all(x['source'].startswith('example.txt') for x in d))
        for f in ['script.exe','x.png']:
            with self.assertRaises(ValueError):rag.extract(f,b)
        with self.assertRaises(ValueError):rag.extract('empty.txt','')
        with self.assertRaises(ValueError):rag.extract('huge.txt','a'*680001)
        w=PdfWriter();w.add_blank_page(width=100,height=100);buf=io.BytesIO();w.write(buf)
        with self.assertRaises(ValueError):rag.extract('blank.pdf',base64.b64encode(buf.getvalue()).decode())
    def test_invalid_vectors(self):
        with patch.object(rag,'request',return_value={'embeddings':[[1.0]]}):
            with self.assertRaises(ValueError):rag.embed(['test'])
    def test_no_silent_fallback(self):
        with patch.object(rag,'MODE','lexical'):
            with self.assertRaises(ValueError):rag.search('test',method='semantic')
            self.assertEqual(rag.search('retrieval augmented generation',method='lexical')['matches'][0]['id'],'KB-03')
if __name__=='__main__':unittest.main(verbosity=2)
