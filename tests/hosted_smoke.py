"""Local reverse-proxy simulation; no cloud deployment or real API traffic."""
import subprocess,sys,os,json,urllib.request,urllib.error,re,socket
with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
origin='https://demo.example';base=f'http://127.0.0.1:{port}';code='fictional-demo-code-for-test-only';key='synthetic-key-not-real'
env={**os.environ,'POLICYLENS_AI':'groq','POLICYLENS_FREE_PLAN_CONFIRMED':'1','GROQ_API_KEY':key,'POLICYLENS_DEMO_CODE':code,'POLICYLENS_ORIGIN':origin}
p=subprocess.Popen([sys.executable,'-m','policylens','serve','--hosted','--port',str(port)],stdout=subprocess.PIPE,text=True,env=env)
op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
try:
    assert origin in p.stdout.readline()
    def get(path,host='demo.example'):
        req=urllib.request.Request(base+path,headers={'Host':host})
        try:
            with op.open(req,timeout=5) as r:return r.status,r.read()
        except urllib.error.HTTPError as e:return e.code,e.read()
    s,html=get('/');assert s==200 and b'content="groq"' in html and key.encode() not in html and code.encode() not in html;print('PASS hosted page and secret isolation')
    token=re.search(r'name="csrf" content="([^"]+)"',html.decode()).group(1)
    assert get('/','bad.example')[0]==403;print('PASS canonical host guard')
    cfg=json.loads(get('/config')[1]);assert cfg['ai_ready'] and cfg['hosted'] and len(cfg['presets'])==6;print('PASS cloud configuration without secrets')
    e=json.loads(get('/examples')[1]);d={**e,'approved':True,'proposed':e['corrected'],'task':'contracts','requirements':'not a fictional preset'}
    def post(path,d,access='',source=origin,t=token):
        req=urllib.request.Request(base+path,data=json.dumps(d).encode(),headers={'Host':'demo.example','Origin':source,'Content-Type':'application/json','X-PolicyLens-Token':t,'X-PolicyLens-Access':access})
        try:
            with op.open(req,timeout=5) as r:return r.status,json.loads(r.read())
        except urllib.error.HTTPError as e:return e.code,json.loads(e.read())
    assert post('/assess',d,source='https://wrong.example')[0]==403;print('PASS cross-origin rejection')
    assert post('/assess',d,t='bad')[0]==403;print('PASS token rejection')
    assert post('/assess',d)[1]['release_status']=='BLOCK';print('PASS hosted deterministic workflow')
    assert post('/repair',d)[1]['after']['release_status']=='INCOMPLETE';print('PASS hosted native gate unchanged')
    assert post('/ai',d)[0]==403;print('PASS hosted AI access code gate')
    status,result=post('/ai',d,code);assert status==400 and 'restricted' in result['error'];print('PASS arbitrary input rejected before cloud request')
    assert post('/ai',{**d,'requirements':cfg['presets'][0],'candidate':'private'},code)[0]==400;print('PASS altered policy rejected before cloud request')
    status,result=post('/ai',{**d,'task':'repair','requirements':cfg['presets'][1]},code);assert status==400 and 'matching' in result['error'];print('PASS mismatched repair contracts rejected before cloud request')
finally:p.terminate();p.wait(timeout=5)
