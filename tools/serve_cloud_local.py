"""Owner-operated, loopback-only Groq demo; key remains in process memory."""
import argparse, getpass, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from policylens.server import serve

def main():
    p=argparse.ArgumentParser();p.add_argument('--compiler',type=Path);p.add_argument('--port',type=int,default=8765);a=p.parse_args()
    if input('Confirm executive permission and Groq Free plan (type FREE): ')!='FREE':return 2
    key=getpass.getpass('Groq API key (hidden, not stored): ').strip()
    if not key:return 2
    os.environ.update(POLICYLENS_AI='groq',POLICYLENS_FREE_PLAN_CONFIRMED='1',GROQ_API_KEY=key)
    try:serve(a.port,a.compiler,False)
    finally:
        for name in ('GROQ_API_KEY','POLICYLENS_FREE_PLAN_CONFIRMED','POLICYLENS_AI'):os.environ.pop(name,None)
    return 0
if __name__=='__main__':sys.exit(main())
