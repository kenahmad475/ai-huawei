"""Actual MCP JSON-RPC client using a local subprocess, no shell or user paths."""
import asyncio,sys,json,os
from . import core
async def call(agent,prompt,csv_text,session):
    if agent not in core.AGENTS: raise ValueError('Unknown agent')
    proc=await asyncio.create_subprocess_exec(sys.executable,'-m','app.mcp_server',stdin=asyncio.subprocess.PIPE,stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.DEVNULL,limit=1250000,env={k:v for k,v in os.environ.items() if k!='AI_API_KEY'})
    trace=[]
    async def send(method,params=None,i=None):
        m={'jsonrpc':'2.0','method':method,'params':params or {}}
        if i is not None: m['id']=i
        proc.stdin.write((json.dumps(m)+'\n').encode()); await proc.stdin.drain()
        trace.append(method)
        if i is None: return
        data=json.loads(await asyncio.wait_for(proc.stdout.readline(),timeout=95))
        if data.get('id')!=i or 'error' in data: raise ValueError('MCP RPC failed')
        return data['result']
    try:
        init=await send('initialize',{'protocolVersion':'2025-06-18','capabilities':{},'clientInfo':{'name':'mission-worker','version':'3.0'}},1)
        if init['protocolVersion']!='2025-06-18': raise ValueError('MCP version mismatch')
        await send('notifications/initialized')
        tools=(await send('tools/list',{},2))['tools']; name=core.TOOLS[agent]
        if name not in {x['name'] for x in tools}: raise ValueError('MCP tool not advertised')
        r=await send('tools/call',{'name':name,'arguments':{'prompt':prompt,'csv_text':csv_text,'session':session}},3)
        if r.get('isError'): raise ValueError(r['content'][0]['text'])
        return {'tool':name,'result':json.loads(r['content'][0]['text']),'mcp':{'version':init['protocolVersion'],'server':init['serverInfo'],'transport':'stdio','methods':trace,'discovered_tools':tools}}
    finally:
        if proc.returncode is None:
            proc.terminate()
            try: await asyncio.wait_for(proc.wait(),3)
            except asyncio.TimeoutError: proc.kill(); await proc.wait()
