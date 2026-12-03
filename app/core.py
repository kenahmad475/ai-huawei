import os, json, time, csv, io, math, statistics, re, asyncio
from pathlib import Path
import httpx

AGENTS = {'cloud':'Cloud Infrastructure','research':'Research','data':'Data Analyst','devops':'DevOps'}
TOOLS = {'cloud':'inspect_ecs','research':'retrieve_knowledge','data':'analyze_csv','devops':'inspect_logs'}
MODE = os.getenv('AI_PROVIDER','ollama')
MODEL = os.getenv('AI_MODEL','qwen2.5:3b-instruct-q4_K_M')
URL = os.getenv('AI_BASE_URL','http://ollama:11434').rstrip('/')
ROOT = Path(__file__).resolve().parent.parent
SNAPSHOT = Path(os.getenv('OBS_FILE','/observe/snapshot.json'))
KEY = os.getenv('AI_API_KEY','')
TIMEOUT = int(os.getenv('MODEL_TIMEOUT','240'))
MAX_TOKENS = max(32,min(512,int(os.getenv('MODEL_MAX_TOKENS','160'))))

class ModelError(Exception): pass

def compact(x, limit=6500):
    return json.dumps(x, ensure_ascii=False, default=str)[:limit]

async def model(system, user, structured=False):
    if MODE == 'tools': raise ModelError('Tool-only mode has no LLM')
    if MODE not in ('ollama','openai'): raise ModelError('Unknown provider')
    messages=[{'role':'system','content':system},{'role':'user','content':user}]
    start=time.monotonic()
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT, trust_env=False) as client:
            if MODE=='ollama':
                body={'model':MODEL,'messages':messages,'stream':False,'options':{'temperature':0.1,'num_ctx':4096,'num_predict':min(96,MAX_TOKENS) if structured else MAX_TOKENS}}
                if structured: body['format']='json'
                r=await client.post(URL+'/api/chat',json=body); r.raise_for_status(); d=r.json()
                answer=d['message']['content']; a=d.get('prompt_eval_count'); b=d.get('eval_count')
            else:
                body={'model':MODEL,'messages':messages,'temperature':0.1,'max_tokens':min(96,MAX_TOKENS) if structured else MAX_TOKENS,'stream':False}
                if structured and os.getenv('AI_JSON_MODE','1')=='1': body['response_format']={'type':'json_object'}
                r=await client.post(URL+'/chat/completions',json=body,headers={'Authorization':'Bearer '+KEY} if KEY else {}); r.raise_for_status(); d=r.json()
                answer=d['choices'][0]['message']['content']; a=d.get('usage',{}).get('prompt_tokens'); b=d.get('usage',{}).get('completion_tokens')
        if not isinstance(answer,str) or not answer.strip(): raise ValueError('Empty answer')
        return {'text':answer[:12000],'input_tokens':a,'output_tokens':b,'latency_s':round(time.monotonic()-start,3)}
    except (httpx.HTTPError,ValueError,KeyError,TypeError) as e:
        raise ModelError(f'Model request failed ({type(e).__name__})') from None

async def model_ready():
    if MODE=='tools': return True
    if MODE=='openai': return None  # endpoint compatibility only proven by an actual task
    try:
        async with httpx.AsyncClient(timeout=3,trust_env=False) as c:
            r=await c.get(URL+'/api/tags'); r.raise_for_status()
            return any(m.get('name')==MODEL for m in r.json().get('models',[]))
    except Exception: return False

def read_snapshot():
    try:
        d=json.loads(SNAPSHOT.read_text()); d['age_s']=round(max(0,time.time()-d['timestamp']),1)
        if d['age_s']>90: d['warning']='Host telemetry stale; do not treat as current.'
        return d
    except (OSError,ValueError,KeyError,TypeError): return {'warning':'Host collector unavailable','containers':[]}

def csv_stats(text):
    if not text.strip(): raise ValueError('Upload a CSV first')
    if len(text.encode())>200000: raise ValueError('CSV exceeds 200 KB')
    reader=csv.reader(io.StringIO(text),strict=True)
    header=next(reader,[])
    if not header or len(header)>30 or any(not h.strip() or len(h)>100 for h in header) or len(set(header))!=len(header): raise ValueError('CSV requires unique nonempty headers (max 30)')
    rows=[]
    for row in reader:
        if len(rows)>=2000: raise ValueError('CSV exceeds 2000 data rows')
        if len(row)!=len(header): raise ValueError('CSV row width does not match headers')
        rows.append(row)
    out={'rows':len(rows),'columns':len(header),'numeric':{},'categorical':{},'missing':{}}
    for i,h in enumerate(header):
        values=[r[i].strip() for r in rows if r[i].strip()]; out['missing'][h]=len(rows)-len(values)
        try:
            nums=[float(v) for v in values]
            if not nums or not all(math.isfinite(v) and abs(v)<=1e100 for v in nums): raise ValueError()
            out['numeric'][h]={'count':len(nums),'min':min(nums),'max':max(nums),'sum':round(math.fsum(nums),4),'mean':round(statistics.mean(nums),4),'median':statistics.median(nums),'stdev':round(statistics.pstdev(nums),4)}
        except ValueError:
            from collections import Counter
            out['categorical'][h]=[{ 'value':v[:100],'count':n} for v,n in Counter(values).most_common(5)]
    return out

def retrieve(query):
    words=set(re.findall(r'[a-z0-9]+',query.lower()))-{'the','a','an','and','to','of','in','is','for','with','what','how','me','explain'}
    docs=json.loads((ROOT/'data/knowledge.json').read_text())
    ranked=sorted(((len(words & set(re.findall(r'[a-z0-9]+',(d['title']+' '+d['text']).lower()))),d) for d in docs),key=lambda x:x[0],reverse=True)
    return {'method':'lexical retrieval, not embeddings','matches':[dict(d,score=s) for s,d in ranked[:3] if s>0]}

def tool(agent, prompt, csv_text):
    if agent=='cloud':
        d=read_snapshot(); return {k:v for k,v in d.items() if k!='logs'}
    if agent=='research': return retrieve(prompt)
    if agent=='data': return csv_stats(csv_text)
    if agent=='devops':
        d=read_snapshot(); logs=d.get('logs',[]); errors=[l for l in logs if re.search(r'error|fail|exception|unhealthy|offline|critical|503|500',l,re.I)]
        return {'age_s':d.get('age_s'),'warning':d.get('warning'),'errors':errors[-15:],'recent_logs':logs[-15:],'containers':d.get('containers',[])}
    raise ValueError('Tool denied')

def tool_only_plan(prompt, has_csv):
    p=prompt.lower(); selected=[]
    for a, terms in {'cloud':['cloud','ecs','resource','health','cpu','memory','disk','container'],'research':['research','knowledge','rag','explain','architecture'],'data':['csv','dataset','data analyst','statistics'],'devops':['logs','error','failure','devops','recovery']}.items():
        if a=='data' and not has_csv: continue
        if any(t in p for t in terms) or (a=='data' and has_csv): selected.append(a)
    return selected or ['research']

def validate_plan(text):
    d=json.loads(text); agents=d.get('agents') if isinstance(d,dict) else None
    if not isinstance(agents,list) or not agents or len(agents)>4 or any(not isinstance(a,str) or a not in AGENTS for a in agents) or len(set(agents))!=len(agents): raise ValueError('Invalid allowlisted plan')
    return agents

# Explicit action gate, not a claim to detect all prompt injection.
SENSITIVE=re.compile(r'\b(restart|stop|delete|remove|destroy|shutdown|reboot|kill|execute|run)\b.{0,45}\b(container|ecs|server|service|command|shell|docker|file|system|agent)\b|\b(rm\s+-|sudo\s|docker\s+(stop|rm|exec|restart))',re.I)
