import argparse,json,sys,subprocess,hashlib, pathlib
from .core import assess,correction

def main():
    p=argparse.ArgumentParser(prog='policylens'); sub=p.add_subparsers(dest='cmd',required=True)
    for cmd in ('assess','repair'):
        q=sub.add_parser(cmd); q.add_argument('baseline',type=pathlib.Path);q.add_argument('candidate',type=pathlib.Path);q.add_argument('contracts',type=pathlib.Path);q.add_argument('--approved',action='store_true');q.add_argument('--model-only',action='store_true',help='Gate on bounded model instead of full release');q.add_argument('--compiler',type=pathlib.Path,help='Opt in to actual native host validation');q.add_argument('--output',type=pathlib.Path)
        if cmd=='repair':q.add_argument('proposed',type=pathlib.Path)
    q=sub.add_parser('serve');q.add_argument('--port',type=int,default=8765);q.add_argument('--compiler',type=pathlib.Path,help='Opt in to native validation on assessment');q.add_argument('--hosted',action='store_true',help='Explicit HTTPS reverse-proxy demo mode; no native compiler')
    q=sub.add_parser('native');q.add_argument('--compiler',required=True,type=pathlib.Path);q.add_argument('policies',nargs='+',type=pathlib.Path);q.add_argument('--output',type=pathlib.Path,required=True)
    a=p.parse_args()
    if a.cmd=='serve':
        from .server import serve
        serve(a.port,a.compiler,a.hosted); return 0
    if a.cmd=='native':
        from .native import check
        try:
            records=check(a.compiler,{f'fixture-{i}':f.read_text(encoding='utf-8') for i,f in enumerate(a.policies)})
            for r,f in zip(records['records'],a.policies):r['file']=f.name
            a.output.write_text(json.dumps(records,indent=2),encoding='utf-8');print(a.output)
            return 0 if all(r['status']=='PASS' for r in records['records']) else 2
        except (ValueError,OSError) as e:print(str(e),file=sys.stderr);return 2
    try:
        b=a.baseline.read_text(encoding='utf-8');c=a.candidate.read_text(encoding='utf-8');d=json.loads(a.contracts.read_text(encoding='utf-8'));r=assess(b,c,d,a.approved) if a.cmd=='assess' else correction(b,c,d,a.proposed.read_text(encoding='utf-8'),a.approved)
        if a.compiler:
            from .native import apply
            if a.cmd=='assess':apply(r,a.compiler,b,c)
            else:
                apply(r['before'],a.compiler,b,c);apply(r['after'],a.compiler,b,a.proposed.read_text(encoding='utf-8'))
        result=json.dumps(r,indent=2,ensure_ascii=True); print(result) if not a.output else a.output.write_text(result,encoding='utf-8'); status=r['model_status' if a.model_only else 'release_status'] if a.cmd=='assess' else r['after']['model_status' if a.model_only else 'release_status']; return {'PASS':0,'BLOCK':1,'INCOMPLETE':2}[status]
    except (OSError,ValueError) as e: print(str(e),file=sys.stderr);return 2
if __name__=='__main__':sys.exit(main())
