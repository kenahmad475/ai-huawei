"""Minimal MCP 2025-06-18 stdio tools server. One specialist per process.
Only read-only tools are advertised. stdout is exclusively JSON-RPC messages.
"""
import os,sys,json,re
from . import core,rag
VERSION='2025-06-18'
AGENT=os.getenv('AGENT_ID','research')

def schema():
    props={'prompt':{'type':'string','minLength':1,'maxLength':3000},'csv_text':{'type':'string','maxLength':200000},'session':{'type':'string','pattern':'^[a-zA-Z0-9_-]{1,64}$'}}
    return {'name':core.TOOLS[AGENT],'description':f'Read-only {core.AGENTS[AGENT]} evidence tool','inputSchema':{'type':'object','properties':props,'required':['prompt'],'additionalProperties':False},'annotations':{'readOnlyHint':True,'destructiveHint':False,'openWorldHint':False}}

def execute(args):
    if not isinstance(args,dict) or set(args)-{'prompt','csv_text','session'}: raise ValueError('Invalid arguments')
    p=args.get('prompt'); csv=args.get('csv_text',''); session=args.get('session','classroom')
    if not isinstance(p,str) or not 0<len(p)<=3000 or not isinstance(csv,str) or len(csv.encode())>200000 or not isinstance(session,str) or not re.fullmatch(r'[a-zA-Z0-9_-]{1,64}',session): raise ValueError('Invalid argument bounds')
    return rag.search(p,session) if AGENT=='research' else core.tool(AGENT,p,csv)

def serve():
    initialized=False; negotiated=False
    for line in sys.stdin:
        ident=None
        try:
            if len(line)>1250000: raise ValueError('Message too large')
            m=json.loads(line); ident=m.get('id'); method=m.get('method'); p=m.get('params',{})
            if m.get('jsonrpc')!='2.0': raise ValueError('Invalid JSON-RPC')
            if method=='notifications/initialized' and negotiated: initialized=True; continue
            if 'id' not in m: continue
            if method=='initialize':
                negotiated=True; result={'protocolVersion':VERSION,'capabilities':{'tools':{}},'serverInfo':{'name':'mission-'+AGENT,'version':'3.0'}}
            elif method=='ping': result={}
            elif not initialized: raise ValueError('Initialize first')
            elif method=='tools/list': result={'tools':[schema()]}
            elif method=='tools/call':
                if p.get('name')!=core.TOOLS[AGENT]: raise ValueError('Tool not allowed')
                try: result={'content':[{'type':'text','text':json.dumps(execute(p.get('arguments',{})),ensure_ascii=False)}],'isError':False}
                except Exception as e: result={'content':[{'type':'text','text':f'Tool execution failed: {type(e).__name__}: {str(e)[:200]}' if isinstance(e,ValueError) else f'Tool execution failed: {type(e).__name__}'}],'isError':True}
            else:
                print(json.dumps({'jsonrpc':'2.0','id':ident,'error':{'code':-32601,'message':'Method not found'}}),flush=True); continue
            print(json.dumps({'jsonrpc':'2.0','id':ident,'result':result}),flush=True)
        except Exception:
            print(json.dumps({'jsonrpc':'2.0','id':ident,'error':{'code':-32602,'message':'Invalid request or forbidden tool'}}),flush=True)
if __name__=='__main__': serve()
