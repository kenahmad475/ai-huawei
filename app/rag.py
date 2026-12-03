"""Local embedding + Qdrant REST. No fake vectors or silent lexical fallback."""
import os,json,uuid,hashlib,re,math,base64,io
import httpx
from . import core
MODE=os.getenv('RAG_MODE','lexical' if core.MODE=='tools' else 'semantic')
EMBED=os.getenv('EMBED_MODEL','nomic-embed-text:v1.5')
EMBED_URL=os.getenv('EMBED_BASE_URL','http://ollama:11434').rstrip('/')
QDRANT=os.getenv('QDRANT_URL','http://qdrant:6333').rstrip('/')
COL='mission_knowledge_v2'
DIM=768

def request(method,url,body=None):
    with httpx.Client(timeout=90,trust_env=False) as c:
        r=c.request(method,url,json=body); r.raise_for_status(); return r.json()

def embed(texts,query=False):
    if not texts or len(texts)>40: raise ValueError('Invalid embedding batch')
    prefix='search_query: ' if query else 'search_document: '
    d=request('POST',EMBED_URL+'/api/embed',{'model':EMBED,'input':[prefix+t for t in texts],'truncate':False,'keep_alive':0})
    vectors=d['embeddings']
    if len(vectors)!=len(texts) or any(len(v)!=DIM or not all(isinstance(x,(float,int)) and math.isfinite(x) for x in v) or not any(v) for v in vectors): raise ValueError('Embedding dimension or content mismatch')
    return vectors

def ensure():
    try: d=request('GET',QDRANT+'/collections/'+COL)
    except httpx.HTTPStatusError as e:
        if e.response.status_code!=404: raise
        try: request('PUT',QDRANT+'/collections/'+COL,{'vectors':{'size':DIM,'distance':'Cosine'}})
        except httpx.HTTPStatusError as x:
            if x.response.status_code!=409: raise
        d=request('GET',QDRANT+'/collections/'+COL)
    if d['result']['config']['params']['vectors']['size']!=DIM: raise ValueError('Unexpected Qdrant vector dimension')

def upsert(docs,scope):
    ensure(); vectors=embed([d['title']+'\n'+d['text'] for d in docs]); points=[]
    for d,v in zip(docs,vectors):
        ident=str(uuid.uuid5(uuid.NAMESPACE_URL,scope+':'+d['id']))
        points.append({'id':ident,'vector':v,'payload':dict(d,scope=scope,embedding_model=EMBED)})
    request('PUT',QDRANT+'/collections/'+COL+'/points?wait=true',{'points':points})
    return len(points)

def seed():
    if MODE!='semantic': return {'mode':MODE,'indexed':0}
    docs=json.loads((core.ROOT/'data/knowledge.json').read_text()); return {'mode':MODE,'indexed':upsert(docs,'seed')}

def search(question,session='classroom',method=None):
    method=method or MODE
    if method=='lexical': return core.retrieve(question)
    if method!='semantic' or MODE!='semantic': raise ValueError('Semantic RAG unavailable in lexical mode')
    v=embed([question],True)[0]; ensure()
    d=request('POST',QDRANT+'/collections/'+COL+'/points/query',{'query':v,'limit':3,'with_payload':True,'with_vector':False,'filter':{'must':[{'key':'embedding_model','match':{'value':EMBED}}, {'should':[{'key':'scope','match':{'value':'seed'}},{'key':'scope','match':{'value':'session:'+session}}]}]}})
    return {'method':'semantic vector retrieval (cosine)','embedding_model':EMBED,'matches':[dict(p['payload'],score=round(p['score'],5)) for p in d['result']['points']]}

def extract(filename,encoded):
    if len(encoded)>680000: raise ValueError('Document exceeds 500 KB')
    raw=base64.b64decode(encoded,validate=True)
    if len(raw)>500000: raise ValueError('Document exceeds 500 KB')
    if filename.lower().endswith('.pdf'):
        from pypdf import PdfReader
        reader=PdfReader(io.BytesIO(raw),strict=True)
        if reader.is_encrypted or len(reader.pages)>15: raise ValueError('PDF must be unencrypted and at most 15 pages')
        pages=[(i+1,p.extract_text() or '') for i,p in enumerate(reader.pages)]
    elif filename.lower().endswith(('.txt','.md')): pages=[(1,raw.decode('utf-8'))]
    else: raise ValueError('Only PDF, TXT and MD are supported')
    chunks=[]; digest=hashlib.sha256(raw).hexdigest()[:16]
    for page,txt in pages:
        txt=re.sub(r'\s+',' ',txt).strip()
        for i in range(0,len(txt),1000):
            part=txt[max(0,i-120):i+1000].strip()
            if part: chunks.append({'id':f'DOC-{digest}-p{page}-{i//1000+1}','title':filename,'text':part,'source':f'{filename} · page {page} · chunk {i//1000+1}'})
            if len(chunks)>40: raise ValueError('Document exceeds 40 text chunks; split it into smaller documents')
    if not chunks: raise ValueError('No extractable text; scanned PDFs need OCR outside this lab')
    return chunks

def ingest(filename,encoded,session):
    if MODE!='semantic': raise ValueError('Document indexing requires semantic mode')
    if session=='evaluation_seed_only' or not re.fullmatch(r'[a-zA-Z0-9_-]{1,64}',session): raise ValueError('Invalid session')
    if not filename or len(filename)>120 or '/' in filename or '\\' in filename: raise ValueError('Invalid filename')
    docs=extract(filename,encoded); ensure()
    # Bounded classroom corpus; dedup by deterministic IDs, conservative cap.
    d=request('POST',QDRANT+'/collections/'+COL+'/points/count',{'exact':True,'filter':{'must':[{'key':'scope','match':{'value':'session:'+session}}]}})
    if d['result']['count']+len(docs)>200: raise ValueError('Session limit: 200 chunks')
    total=request('POST',QDRANT+'/collections/'+COL+'/points/count',{'exact':True})
    if total['result']['count']+len(docs)>2000: raise ValueError('Lab corpus limit: 2000 chunks')
    return {'indexed':upsert(docs,'session:'+session),'filename':filename,'scope':session,'ids':[x['id'] for x in docs]}
