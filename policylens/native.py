"""Explicit opt-in host compiler validation. Does not push, compile binaries, or deploy."""
from pathlib import Path
import subprocess,tempfile
from .core import digest

def compiler_path(value):
    p=Path(value).resolve()
    if p.name.lower() not in ('secpolcompile','secpolcompile.exe') or not p.is_file():raise ValueError('Supply the full path to your trusted, installed secpolcompile executable')
    return p

def check(compiler,policies):
    compiler=compiler_path(compiler);records=[]
    with tempfile.TemporaryDirectory(prefix='policylens-') as tmp:
        for role,source in policies.items():
            f=Path(tmp)/f'{role}.txt';f.write_bytes(source.encode('utf-8'));record={'role':role,'sha256':digest(source)}
            try:
                r=subprocess.run([str(compiler),str(f)],capture_output=True,timeout=60,check=False,cwd=tmp)
                record.update(exit_code=r.returncode,stdout=r.stdout.decode(errors='replace')[:16000],stderr=r.stderr.decode(errors='replace')[:16000])
                record['status']='PASS' if r.returncode==0 else 'UNAVAILABLE' if r.returncode in (129,130,131,132,133) or r.returncode<0 else 'FAIL'
            except (OSError,subprocess.TimeoutExpired) as e:record.update(status='UNAVAILABLE',error=type(e).__name__)
            records.append(record)
    return {'compiler':compiler.name,'method':'local host validation without -o; normalized UTF-8 input hashes','records':records}

def apply(report,compiler,baseline,candidate):
    native=check(compiler,{'baseline':baseline,'candidate':candidate});report['native_evidence']=native
    states={r['status'] for r in native['records']};report['native_status']='FAIL' if 'FAIL' in states else 'PASS' if states=={'PASS'} else 'UNAVAILABLE'
    report['release_status']='BLOCK' if report['model_status']=='BLOCK' or report['native_status']=='FAIL' else 'PASS' if report['model_status']=='PASS' and report['native_status']=='PASS' else 'INCOMPLETE'
    return report
