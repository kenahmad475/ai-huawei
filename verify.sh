#!/usr/bin/env bash
set -Eeuo pipefail
cd -- "$(dirname -- "$0")"
source ./common.sh
# Actual deployment acceptance; does not execute host mutations beyond ordinary read-only task.
port=$(getenv APP_PORT); port=${port:-8080}; bind=$(getenv BIND_ADDRESS); bind=${bind:-127.0.0.1}
python3 - "http://$bind:$port" <<'PY'
import json,sys,time,urllib.request
sys.stdout.reconfigure(line_buffering=True)
base=sys.argv[1]
def call(path,body=None):
    data=None if body is None else json.dumps(body).encode()
    with urllib.request.urlopen(urllib.request.Request(base+path,data=data,headers={'Content-Type':'application/json'}),timeout=210) as r:return json.load(r)
o=call('/api/overview'); print('Overview:',o['version'],o['graph_engine'],o['transport'],o['rag_mode'],o['provider']); assert o['version']=='3.0.0' and all(o['agents'].values()),o
assert o['provider']!='ollama' or o['model_ready'] is True,o
k=call('/api/knowledge/status'); assert k['ready'],k; print('Knowledge:',k)
if o['rag_mode']=='semantic':
    r=call('/api/knowledge/search',{'prompt':'What is retrieval augmented generation?','method':'semantic'}); assert r['matches'],r; print('Semantic retrieved:',[m['id'] for m in r['matches']])
for target,prompt,extra in [('data','Analyze CSV statistics',{'csv_text':'x\n1\n3\n'}),('research','What is retrieval augmented generation?',{})]:
    print('Testing',target,'(live inference may be slow)',flush=True)
    t=call('/api/tasks',dict(prompt=prompt,target=target,session='acceptance',**extra))['id']; start=time.monotonic()
    while time.monotonic()-start<o.get('task_timeout',1800)+120:
        d=call('/api/tasks/'+t); status=d['task']['status']
        if status not in ('queued','running'):break
        time.sleep(3)
    assert status=='success',d
    assert any(e['kind']=='mcp_trace' for e in d['events']),d
    if o['transport']=='a2a':assert any(e['kind']=='a2a_message' for e in d['events']),d
    assert len(d['checkpoints'])==3,d
    if o['provider']!='tools': assert any(e['kind']=='model_usage' for e in d['events']),d
    if target=='data':assert d['task']['result']['agents'][0]['evidence']['numeric']['x']['mean']==2,d
    print('PASS:',target,t,status,'MCP, graph, evidence', 'model called' if o['provider']!='tools' else 'tool-only')
print('Acceptance passed for direct specialist missions. Run collaboration, failure/recovery and benchmark manually as documented.')
PY
