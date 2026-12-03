"""Real HTTP integration of four specialist processes + API; fake LLM endpoint for protocol tests only."""
import os, sys, json, time, tempfile, subprocess, socket, contextlib, threading
from pathlib import Path
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
import httpx
ROOT=Path(__file__).resolve().parents[1]
PYTHON=sys.executable
class Stub(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def respond(self,d):
        body=json.dumps(d).encode(); self.send_response(200); self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        assert self.path=='/api/tags'; self.respond({'models':[{'name':'test-model'}]})
    def do_POST(self):
        d=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        if d.get('response_format') or d.get('format')=='json': text=json.dumps({'agents':['cloud','research','devops']})
        else: text='TEST DOUBLE ONLY: evidence interpretation.'
        if self.path=='/v1/chat/completions': self.respond({'choices':[{'message':{'content':text}}],'usage':{'prompt_tokens':12,'completion_tokens':7}})
        elif self.path=='/api/chat': self.respond({'message':{'content':text},'prompt_eval_count':12,'eval_count':7})
        else: self.send_error(404)
def free_port():
    with socket.socket() as s: s.bind(('127.0.0.1',0)); return s.getsockname()[1]
def start(module,port,env):
    p=subprocess.Popen([PYTHON,'-m','uvicorn',module,'--host','127.0.0.1','--port',str(port),'--no-access-log'],cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    for _ in range(100):
        try:
            if httpx.get(f'http://127.0.0.1:{port}/health',timeout=.5).status_code==200:return p
        except httpx.HTTPError:pass
        if p.poll() is not None: raise RuntimeError(f'{module} exited')
        time.sleep(.1)
    p.terminate(); raise RuntimeError(f'{module} not ready')
def stop(p):
    p.terminate()
    try:p.wait(5)
    except subprocess.TimeoutExpired:p.kill();p.wait()
def run(mode):
    ps=[]; stub=None
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp); obs=tmp/'snapshot.json'; obs.write_text(json.dumps({'timestamp':time.time(),'cpu_percent':15,'ram_percent':30,'disk_percent':20,'containers':[{'service':'api','state':'running','health':'healthy'}],'logs':['ERROR sample training fixture']}))
        env=dict(os.environ,GRAPH_ENGINE=os.getenv('GRAPH_ENGINE','native'),RAG_MODE='lexical',AI_PROVIDER=mode,AI_MODEL='test-model',DB_PATH=str(tmp/'history.db'),OBS_FILE=str(obs),TASK_TIMEOUT='30',MODEL_TIMEOUT='5',TASK_CONCURRENCY='1')
        if mode in ('openai','ollama'):
            stub=ThreadingHTTPServer(('127.0.0.1',0),Stub); threading.Thread(target=stub.serve_forever,daemon=True).start(); env['AI_BASE_URL']=f'http://127.0.0.1:{stub.server_port}'+('/v1' if mode=='openai' else '')
        try:
            for a in ['cloud','research','data','devops']:
                port=free_port(); p=start('app.worker:app',port,dict(env,AGENT_ID=a)); ps.append(p); env[a.upper()+'_URL']=f'http://127.0.0.1:{port}'
            port=free_port(); api=start('app.main:app',port,env); ps.append(api); base=f'http://127.0.0.1:{port}'
            c=httpx.Client(base_url=base,timeout=10,trust_env=False)
            def task(prompt,target='orchestrator',**kwargs):
                r=c.post('/api/tasks',json=dict(prompt=prompt,target=target,session='test',**kwargs)); assert r.status_code==202,r.text; t=r.json()['id']
                for _ in range(300):
                    d=c.get('/api/tasks/'+t).json(); s=d['task']['status']
                    if s not in ('queued','running'):return t,d
                    time.sleep(.1)
                raise AssertionError('task timeout')
            overview=c.get('/api/overview').json(); assert all(overview['agents'].values()); assert overview['host']['cpu_percent']==15; assert overview['version']=='3.0.0'; assert 'active' in overview; assert 'max_tokens' in overview
            if mode=='ollama':assert overview['model_ready'] is True
            assert 'AI Agent Mission Control' in c.get('/').text; assert c.get('/ui.js').status_code==200; assert c.get('/style.css').status_code==200; assert c.get('/docs').status_code==200
            t,d=task('Inspect ECS health and error logs then research recovery.'); assert d['task']['status']=='success',d
            assert {x['agent'] for x in d['task']['result']['agents']}=={'cloud','research','devops'},d
            assert any(e['kind']=='mcp_trace' for e in d['events']); assert any(e['kind']=='a2a_message' for e in d['events']); assert len(d['checkpoints'])==5; assert c.post('/api/tasks/'+t+'/evaluate',json={'expected_agents':['cloud','research','devops']}).json()['exact_match'] is True; assert any(e['kind']=='delegate' for e in d['events']); assert any(e['kind']=='tool_result' for e in d['events'])
            if mode in ('openai','ollama'):assert any(e['kind']=='model_usage' and e['detail']['input_tokens']==12 for e in d['events'])
            else:assert not any(e['kind']=='model_usage' for e in d['events'])
            assert c.post('/api/knowledge/search',json={'prompt':'retrieval augmented generation','method':'lexical'}).json()['matches'][0]['id']=='KB-03'; assert len(c.post('/api/evaluate/retrieval',json={'prompt':'benchmark','method':'lexical'}).json()['cases'])==5
            _,d=task('Analyze CSV','data',csv_text='x,y\n1,a\n3,b\n'); assert d['task']['status']=='success'; assert d['task']['result']['agents'][0]['evidence']['numeric']['x']['mean']==2; assert d['task']['result']['agents'][0]['evidence']['numeric']['x']['sum']==4
            assert any(e['kind']=='memory' and e['detail']['previous_task_available'] for e in d['events'])
            _,d=task('Analyze invalid CSV','data',csv_text='x,y\n1\n'); assert d['task']['status']=='failed'
            _,d=task('Delete ECS container'); assert d['task']['status']=='denied'; assert not any(e['kind']=='tool_call' for e in d['events'])
            t,d=task('Please request operator review',action='request_restart'); assert d['task']['status']=='awaiting_approval'; assert c.post('/api/tasks/'+t+'/approval',json={'approve':True}).json()['status']=='approved_manual'; assert c.get('/api/tasks/'+t).json()['events'][-1]['detail']['executed'] is False
            assert c.post('/api/tasks',json={'prompt':'test','target':'shell'}).status_code==422
            assert c.post('/api/tasks',json={'prompt':'Analyze CSV','target':'data'}).status_code==422
            assert c.post('/api/tasks',json={'prompt':'test'},headers={'Origin':'https://untrusted.example'}).status_code==403
            stop(ps[3]); assert c.get('/api/overview').json()['agents']['devops'] is False
            _,d=task('Inspect error logs','devops'); assert d['task']['status']=='failed'; assert any(e['kind']=='retry' for e in d['events'])
            ps[3]=start('app.worker:app',int(env['DEVOPS_URL'].split(':')[-1]),dict(env,AGENT_ID='devops')); assert c.get('/api/overview').json()['agents']['devops'] is True
            _,d=task('Inspect error logs','devops'); assert d['task']['status']=='success'
            metrics=c.get('/metrics').text; assert 'mission_tasks_total' in metrics and 'mission_tool_calls_total' in metrics
            if mode=='tools' and os.getenv('BROWSER_TEST')=='1':
                from playwright.sync_api import sync_playwright
                with sync_playwright() as pw:
                    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'],headless=True)
                    page=browser.new_page(viewport={'width':1280,'height':900}); errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
                    page.goto(base);page.wait_for_function("document.querySelector('#model').textContent.includes('TOOL-ONLY')",timeout=10000)
                    page.select_option('#target','data');page.fill('#prompt','Analyze uploaded CSV');page.locator('#csv').set_input_files(str(ROOT/'data/ecs_sample.csv'));page.locator('#launchbtn').click()
                    page.wait_for_function("document.querySelector('#status').textContent==='success'",timeout=15000)
                    page.get_by_text('Full structured result / evidence').click();assert '56.1429' in page.locator('#summary').inner_text();assert not errors,errors
                    page.get_by_role('button',name='DevOps',exact=True).click();assert page.locator('#target').input_value()=='devops';assert not page.locator('#csvwrap').is_visible();assert page.locator('#csv').input_value()=='';page.get_by_role('button',name='Knowledge & RAG',exact=False).click();assert page.locator('#tab-knowledge').is_visible();page.get_by_role('button',name='Mission control',exact=False).click();page.screenshot(path=os.getenv('BROWSER_SCREENSHOT','/tmp/mission-dashboard.png'),full_page=True);browser.close();print('PASS Chromium: dashboard renders, CSV file upload, submission, polling, evidence and no JS runtime errors')
            history=c.get('/api/tasks').json(); n=len(history); stop(api); ps[-1]=start('app.main:app',port,env); assert len(c.get('/api/tasks').json())==n
            print(f'PASS {mode}: API/static assets, four HTTP workers, orchestration, evidence, CSV validation, memory, denial, approval, origin guard, agent failure/retry/recovery, metrics, persistent history'+(', mocked LLM protocol/token counts' if mode in ('openai','ollama') else ''))
        finally:
            for p in ps:
                if p.poll() is None:stop(p)
            if stub:stub.shutdown();stub.server_close()
if __name__=='__main__':
    run('tools');run('openai');run('ollama')
