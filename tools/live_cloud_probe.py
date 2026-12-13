"""One explicit live request, fictional fixtures only; never run without owner approval."""
import argparse,getpass,json,os,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from policylens.cloud import ask_cloud,fixture,PRESETS,ROOT,CloudProposalError,preset_contracts
from policylens.core import assess

def main():
    p=argparse.ArgumentParser();p.add_argument('--task',choices=['contracts','repair'],default='contracts');p.add_argument('--preset',type=int,choices=range(len(PRESETS)),default=0);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if input('Confirm executive permission and Groq Free plan (type FREE): ')!='FREE':print('Cancelled');return 2
    if a.output.exists():print('Output already exists; choose a new path');return 2
    key=getpass.getpass('Groq API key (hidden, not stored): ').strip()
    if not key:print('Cancelled');return 2
    os.environ['GROQ_API_KEY']=key;os.environ['POLICYLENS_FREE_PLAN_CONFIRMED']='1'
    b,c=fixture('baseline'),fixture('candidate');doc=preset_contracts(PRESETS[a.preset])
    try:
        r=ask_cloud(a.task,b,c,PRESETS[a.preset],doc if a.task=='repair' else None)
        out={'evidence_type':'live_provider_response_requires_review','task':a.task,'preset':a.preset,'requirements':PRESETS[a.preset],'result':r}
        if a.task=='contracts':out['assessment_of_proposal']=assess(b,c,r['proposal'],False)
        a.output.write_text(json.dumps(out,indent=2,ensure_ascii=True),encoding='utf-8');print(f'Wrote {a.output}; review contract semantics and model evidence. No native validation.');return 0
    except CloudProposalError as e:
        rejected={'evidence_type':'live_provider_response_rejected','task':a.task,'preset':a.preset,'diagnostic':e.evidence}
        a.output.write_text(json.dumps(rejected,indent=2,ensure_ascii=True),encoding='utf-8')
        print(f'Rejected proposal: {e}. Diagnostic evidence written to {a.output}; no verified contract result.',file=sys.stderr);return 2
    except ValueError as e:print(str(e),file=sys.stderr);return 2
    finally:os.environ.pop('GROQ_API_KEY',None);os.environ.pop('POLICYLENS_FREE_PLAN_CONFIRMED',None)
if __name__=='__main__':sys.exit(main())
