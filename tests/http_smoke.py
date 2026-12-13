"""End-to-end HTTP API integration, no browser dependency."""
import subprocess,sys,json,urllib.request,urllib.error,re
from pathlib import Path
p=subprocess.Popen([sys.executable,'-m','policylens','serve','--port','18765'],stdout=subprocess.PIPE,text=True)
base='http://127.0.0.1:18765'; opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
try:
    assert 'http://' in p.stdout.readline()
    def get(path):return opener.open(base+path,timeout=5).read()
    token=re.search(r'name="csrf" content="([^"]+)"',get('/').decode()).group(1)
    assert b'PolicyLens AI' in get('/?utm_source=chatgpt.com') and json.loads(get('/health?probe=1'))['status']=='ok';print('PASS query-string GET routing')
    assert b'PolicyLens' in get('/app.js') and b'.twocol' in get('/style.css');print('PASS static application assets')
    e=json.loads(get('/examples')); d={**e,'approved':False,'proposed':e['corrected']}
    def post(path,body,valid=True):
        req=urllib.request.Request(base+path,data=json.dumps(body).encode(),headers={'Origin':base,'Content-Type':'application/json','X-PolicyLens-Token':token if valid else 'bad'})
        try:
            with opener.open(req,timeout=10) as r:return r.status,json.loads(r.read())
        except urllib.error.HTTPError as e:return e.code,json.loads(e.read())
    assert post('/assess',d,False)[0]==403;print('PASS request token enforcement')
    assert post('/assess',d)[1]['model_status']=='INCOMPLETE';print('PASS approval gate')
    d['approved']=True; s,r=post('/assess',d);assert s==200 and r['release_status']=='BLOCK';print('PASS deterministic block')
    s,r=post('/repair',d);assert s==200 and r['resolved']==['SC-01','SC-02'] and r['broken']==[] and r['after']['release_status']=='INCOMPLETE';print('PASS correction and native evidence gate')
    assert post('/assess',{**d,'candidate':'type a; unsupported;'})[1]['model_status']=='INCOMPLETE';print('PASS fail closed on unsupported syntax')
    assert post('/assess',{**d,'candidate':42})[0]==400;print('PASS invalid input rejected')
    assert post('/ai',{**d,'approved':False,'task':'repair','requirements':'test','port':8081})[0]==400;print('PASS AI repair requires approval')
finally:p.terminate();p.wait(timeout=5)
