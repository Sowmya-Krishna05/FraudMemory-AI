"""Single-analyst demo. Only synthetic data belongs here."""
import os, re, json, sqlite3, uuid, threading, webbrowser, sys
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from contextlib import closing

ROOT = Path(__file__).resolve().parent
BANK = os.getenv('HINDSIGHT_BANK_ID','fraudmemory-demo')
BASE = os.getenv('HINDSIGHT_API_URL','https://api.hindsight.vectorize.io').rstrip('/')
KEY = os.getenv('HINDSIGHT_API_KEY','').strip()
LIVE = bool(KEY or os.getenv('HINDSIGHT_API_URL'))
MODE = 'Hindsight' if LIVE else 'Local'
DB = ROOT/'cases.sqlite'
LOCK = threading.Lock()
FIELDS = ['amount','payee','device','story','new','rush']

def remote(path, data):
    if not re.fullmatch('[a-zA-Z0-9_-]+',BANK):
        raise ValueError('Use a simple bank ID.')
    headers={'Content-Type':'application/json'}
    if KEY:
        headers['Authorization']='Bearer '+KEY
    req=Request(f'{BASE}/v1/default/banks/{BANK}/memories'+path,json.dumps(data).encode(),headers)
    with urlopen(req,timeout=90) as r:
        return json.load(r)

def diagnose(exc):
    if isinstance(exc, HTTPError):
        hint = {401:'Copy the full API key again without quotes or Bearer.',
                403:'Check key permissions and bank access.',
                402:'Check your Cloud credits.',
                404:'Check the exact bank ID and API host.',
                422:'The API rejected the request format.',
                429:'Check quota or retry after a pause.'}.get(exc.code,'Check your Cloud service and endpoint.')
        msg = f'Hindsight HTTP {exc.code}. {hint}'
    else:
        cause = getattr(exc,'reason',exc)
        msg = f'Hindsight {type(cause).__name__}. Check network, DNS, certificates and API host.'
    print(msg,flush=True)
    return msg

def validate(x):
    if not isinstance(x,dict) or set(x)!=set(FIELDS):
        raise ValueError('Check all fields.')
    if type(x['amount'])!=int or not 1<=x['amount']<=10000000:
        raise ValueError('Enter whole rupees from 1 to 10,000,000.')
    for k in ['payee','device','story']:
        if not isinstance(x[k],str) or not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9 .@_-]{1,99}',x[k]):
            raise ValueError('Check '+k+' (2–100 letters, digits or simple punctuation).')
        x[k]=x[k].strip().lower()
    if any(type(x[k])!=bool for k in ['new','rush']):
        raise ValueError('Invalid flags.')
    return x

def describe(x):
    return f"Payment of INR {x['amount']} to {x['payee']} from device {x['device']} for {x['story']}. First payment: {x['new']}. Urgent: {x['rush']}."

def assess(x, rows):
    facts=[]
    if x['new']: facts.append(['First payment to recipient',20])
    if x['rush']: facts.append(['Urgency reported',15])
    if x['amount']>=25000: facts.append(['Amount at least ₹25,000',15])
    base=sum(v for _,v in facts)
    matches=[]
    for r in rows:
        y=r['case']
        shared=[k for k in ['device','payee','story'] if x[k]==y[k]]
        if not shared: continue
        strong='payee' in shared or 'device' in shared
        weight=(40+15*(len(shared)-1) if strong else 10) if r['label']=='Fraud' else (-15 if len(shared)>=2 and 'payee' in shared else 0)
        matches.append(dict(**r,shared=shared,weight=weight))
    up=max([0]+[m['weight'] for m in matches])
    down=min([0]+[m['weight'] for m in matches])
    score=max(0,min(100,base+up+down))
    conflict=bool(up and down)
    if conflict:
        action='Manual review'
        guidance='Resolve conflicting evidence before deciding whether to escalate.'
    elif score>=70:
        action='Escalate'
        guidance='Compare linked cases before escalating to a specialist.'
    elif score>=30:
        action='Manual review'
        guidance='Verify the payment context independently.'
    else:
        action='Routine review'
        guidance='Continue standard checks.'
    return dict(base=base,score=score,facts=facts,matches=matches,conflict=conflict,
                action=action,guidance=guidance)

def handle(d):
    scope=BASE+'/'+BANK if LIVE else 'local'
    with LOCK, closing(sqlite3.connect(DB)) as db:
        db.execute('CREATE TABLE IF NOT EXISTS records(scope TEXT,id TEXT PRIMARY KEY,data TEXT)')
        rows=[json.loads(v) for v, in db.execute('SELECT data FROM records WHERE scope=? ORDER BY rowid DESC',(scope,))]
        state=dict(mode=MODE,bank=BANK if LIVE else 'offline',rows=rows)
        if d['action']=='list': return state
        x=validate(d['case'])
        if d['action']=='retain':
            label=d['label']
            if label not in ['Fraud','Genuine']: raise ValueError('Choose a verdict.')
            if any(r['case']==x for r in rows): raise ValueError('This exact case is already recorded.')
            uid='FM'+uuid.uuid4().hex[:10]
            record=dict(id=uid,case=x,label=label)
            if LIVE:
                result=remote('',{'items':[dict(content=f'Analyst confirmed {label} in case {uid}. '+describe(x),document_id=uid,metadata={'case_id':uid})],'async':False})
                if not result.get('success'): raise RuntimeError()
            db.execute('INSERT INTO records VALUES(?,?,?)',(scope,uid,json.dumps(record)))
            db.commit()
            return dict(state,rows=[record]+rows,saved=uid)
        if d['action']!='review': raise ValueError('Unknown action.')
        candidates=rows
        if LIVE:
            try:
                hits=remote('/recall',{'query':'Which past fraud or genuine cases share this device, payee or story? '+describe(x),'max_tokens':2048})['results']
                ids=set()
                for h in hits:
                    # Only structured identifiers can link a recall hit to a verdict.
                    doc=h.get('document_id')
                    meta=(h.get('metadata') or {}).get('case_id')
                    if doc is not None and meta is not None and doc!=meta:
                        continue
                    ref=doc if doc is not None else meta
                    if isinstance(ref,str) and re.fullmatch(r'FM[a-f0-9]{10}',ref):
                        ids.add(ref)
                candidates=[r for r in rows if r['id'] in ids]
            except Exception as exc:
                return dict(state,**assess(x,[]),retrieved=None,warning=diagnose(exc))
        return dict(state,**assess(x,candidates),retrieved=len(candidates))

class Handler(BaseHTTPRequestHandler):
    def send(self,status,body,kind='application/json'):
        self.send_response(status)
        self.send_header('Content-Type',kind+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Frame-Options','DENY')
        self.end_headers()
        self.wfile.write(body if isinstance(body,bytes) else json.dumps(body).encode())
    def do_GET(self):
        if self.path=='/favicon.ico': return self.send(204,b'')
        if self.path!='/': return self.send_error(404)
        self.send(200,(ROOT/'index.html').read_bytes(),'text/html')
    def do_POST(self):
        if self.path!='/api' or self.headers.get('Origin')!='http://127.0.0.1:8765' or self.headers.get('Content-Type')!='application/json':
            return self.send_error(403)
        try:
            n=int(self.headers['Content-Length'])
            if not 0<n<=4096: raise ValueError('Invalid request size.')
            self.send(200,handle(json.loads(self.rfile.read(n))))
        except OSError as e: self.send(502,dict(error=diagnose(e)))
        except ValueError as e: self.send(400,dict(error=str(e)))
        except Exception: self.send(502,dict(error='Operation failed. Check storage and memory connection before retrying.'))

if __name__=='__main__':
    server=ThreadingHTTPServer(('127.0.0.1',8765),Handler)
    print(MODE,'http://127.0.0.1:8765')
    if '--headless' not in sys.argv: webbrowser.open('http://127.0.0.1:8765')
    server.serve_forever()
