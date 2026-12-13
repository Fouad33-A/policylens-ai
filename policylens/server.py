from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import json, secrets, os, threading
from urllib.parse import urlsplit
from .cloud import ask_cloud, configured, PRESETS, Quota, QuotaWait
from .core import assess,correction
from .ai import ask
ROOT=Path(__file__).resolve().parent.parent

def serve(port,compiler=None,hosted=False):
    mode=os.getenv('POLICYLENS_AI','local')
    if mode not in ('local','groq','off'):raise ValueError('Invalid AI configuration')
    origin=f'http://127.0.0.1:{port}'
    code=os.getenv('POLICYLENS_DEMO_CODE','')
    if hosted:
        if compiler:raise ValueError('Hosted mode cannot invoke a native compiler')
        if mode=='local':raise ValueError('Hosted mode forbids loopback inference')
        origin=os.getenv('POLICYLENS_ORIGIN','')
        u=urlsplit(origin)
        if u.scheme!='https' or not u.hostname or u.username or u.password or u.path or u.query or u.fragment or u.netloc!=u.hostname:raise ValueError('Set exact HTTPS POLICYLENS_ORIGIN without a trailing slash')
        if mode=='groq' and (len(code)<20 or not configured()):raise ValueError('Hosted AI requires a strong demo access code and confirmed free-tier credential')
    host=urlsplit(origin).netloc
    if compiler:
        from .native import compiler_path,apply
        compiler=compiler_path(compiler)
    quota=Quota(interval=20 if hosted else 0)
    token=secrets.token_urlsafe(32)
    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            self.request.settimeout(15)
            super().setup()
        def send(self,data,kind='application/json',status=200):
            self.send_response(status);self.send_header('Content-Type',kind);self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');self.send_header('X-Robots-Tag','noindex, nofollow');self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self'; object-src 'none'; frame-ancestors 'none'");self.end_headers();self.wfile.write(data)
        def out(self,v,status=200):self.send(json.dumps(v).encode(),'application/json',status)
        def allowed(self):return self.headers.get('Host')==host
        def do_GET(self):
            if not self.allowed():return self.out({'error':'Invalid host'},403)
            path=urlsplit(self.path).path
            if path=='/':return self.send((ROOT/'policylens/web/index.html').read_text(encoding='utf-8').replace('__TOKEN__',token).replace('__MODE__',mode).replace('__HOSTED__','true' if hosted else 'false').encode(),'text/html; charset=utf-8')
            if path in ('/app.js','/style.css'):return self.send((ROOT/'policylens/web'/path[1:]).read_bytes(),'text/javascript' if path.endswith('js') else 'text/css')
            if path=='/health':return self.out({'status':'ok','mode':mode,'hosted':hosted})
            if path=='/config':return self.out({'mode':mode,'hosted':hosted,'ai_ready':configured() if mode=='groq' else mode=='local','presets':PRESETS if mode=='groq' else [],'quota':quota.status() if mode=='groq' else None})
            if path=='/examples':return self.out({k:(ROOT/'examples'/f'{k}.txt').read_text(encoding='utf-8') for k in ('baseline','candidate','corrected')}|{'contracts':json.loads((ROOT/'examples/contracts.json').read_text(encoding='utf-8'))})
            return self.out({'error':'Not found'},404)
        def do_POST(self):
            if not self.allowed() or self.headers.get('Origin')!=origin or self.headers.get('X-PolicyLens-Token')!=token:return self.out({'error':'Forbidden'},403)
            try:
                n=int(self.headers.get('Content-Length','0'))
                if not 0<n<=1_000_000:raise ValueError('Invalid request size')
                d=json.loads(self.rfile.read(n)); b,c,doc=d['baseline'],d['candidate'],d['contracts']; approved=d.get('approved') is True
                if not isinstance(b,str) or not isinstance(c,str) or max(len(b),len(c))>200_000:raise ValueError('Invalid policy input')
                if self.path=='/assess':r=assess(b,c,doc,approved)
                elif self.path=='/repair':
                    if not isinstance(d['proposed'],str):raise ValueError('Invalid proposal')
                    r=correction(b,c,doc,d['proposed'],approved)
                elif self.path=='/ai':
                    if d['task']=='repair' and not approved:raise ValueError('Approve contracts before requesting repair')
                    if mode=='off':raise ValueError('AI disabled in this workspace')
                    if hosted and not secrets.compare_digest(self.headers.get('X-PolicyLens-Access','').encode(),code.encode()):return self.out({'error':'AI demo access code required'},403)
                    r=ask_cloud(d['task'],b,c,d['requirements'],doc,quota=quota) if mode=='groq' else ask(d['task'],b,c,d['requirements'],doc,d.get('port',8081))
                else:return self.out({'error':'Not found'},404)
                if compiler and self.path=='/assess':apply(r,compiler,b,c)
                if compiler and self.path=='/repair':
                    apply(r['before'],compiler,b,c);apply(r['after'],compiler,b,d['proposed'])
                if self.path=='/ai' and mode=='groq':r['quota']=quota.status()
                self.out(r)
            except QuotaWait as e:self.out({'error':str(e),'retry_after':e.retry_after},429)
            except (ValueError,TypeError,KeyError,AssertionError) as e:
                error={'error':str(e) or 'Invalid request'}
                if self.path=='/ai' and mode=='groq':error['quota']=quota.status()
                self.out(error,400)
        def log_message(self,*args):pass
    class BoundedServer(ThreadingHTTPServer):
        slots=threading.BoundedSemaphore(16)
        def process_request(self,request,address):
            if not self.slots.acquire(blocking=False):
                self.shutdown_request(request);return
            try:super().process_request(request,address)
            except BaseException:self.slots.release();raise
        def process_request_thread(self,request,address):
            try:super().process_request_thread(request,address)
            finally:self.slots.release()
    httpd=BoundedServer(('0.0.0.0' if hosted else '127.0.0.1',port),Handler);print(f'PolicyLens AI: {origin} ({mode})',flush=True)
    try:httpd.serve_forever()
    except KeyboardInterrupt:pass
    finally:httpd.server_close()
