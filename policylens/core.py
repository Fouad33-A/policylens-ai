"""Conservative explicit-grant model of a documented subset of QNX SDP 8.0."""
from dataclasses import dataclass, field
import re, json, hashlib
from collections import deque

NAME = r'[A-Za-z_][A-Za-z0-9_]*'
ABILITY = r'[A-Za-z_][A-Za-z0-9_/]*'
NUM = r'(?:0[xX][0-9a-fA-F]+|0[0-7]*|[1-9][0-9]*)'
TOKEN = re.compile(rf'{NUM}|{ABILITY}|[{{}}:;,\-]')
DOMAINS = ('root','nonroot')
MAX = 2**53-1 # exact JSON integer boundary for browser/CLI parity
# Explicit static ability vocabulary from QNX 8.0 Abilities Reference.
STATIC=set('able_create able_priv channel_connect child_newapp chroot clockset confset connection cpumode default_timer_tolerance event fork getid high_resolution_timer hyp interrupt io mac_policy map_fixed mem_add mem_lock mem_peer mem_phys mem_special mountifs msg_queue pathspace path_trust pgrp power priority privreg prot_exec prot_write_and_exec public_channel rconstraint reboot rlimit rlimit_peer rsrcdbmgr runstate runstate_burst sandbox schedule server_monitor session setgid settypeid setuid sigev_thread signal spawn spawn_setgid spawn_setuid srandom swap trace umask untrusted_exec wait xprocess_able xprocess_debug xprocess_mem_read xprocess_query gain_priv'.split())

def digest(s): return hashlib.sha256(s.encode('utf-8')).hexdigest()
def number(s):
    if not re.fullmatch(NUM,s): raise ValueError('Expected unsigned integer')
    n=int(s,16 if s.lower().startswith('0x') else 8 if s.startswith('0') else 10)
    if n>MAX: raise ValueError('Integer exceeds exact browser JSON range (2^53-1)')
    return n

def lex(text):
    text=re.sub(r'#[^\n]*',lambda m:' '*len(m[0]),text)
    out=[]; pos=0; line=1
    while pos<len(text):
        if text[pos].isspace():
            if text[pos]=='\n': line+=1
            pos+=1; continue
        m=TOKEN.match(text,pos)
        if not m: out.append((text[pos],line)); pos+=1; continue
        out.append((m[0],line)); pos=m.end()
    return out

@dataclass
class Policy:
    types:set=field(default_factory=set)
    grants:dict=field(default_factory=dict) # (type,domain,kind,name) -> {value: lines}
    issues:list=field(default_factory=list)
    abilities:set=field(default_factory=lambda:set(STATIC))
    def add(self,key,val,line): self.grants.setdefault(key,{}).setdefault(val,set()).add(line)
    def values(self,key): return set(self.grants.get(key,{}))


def parse(text):
    p=Policy(); chunks=[]; chunk=[]
    if len(text)>200_000: p.issues.append({'line':1,'message':'Input exceeds 200,000 characters'}); return p
    for t,line in lex(text):
        if t==';':
            if chunk: chunks.append(chunk); chunk=[]
            else: p.issues.append({'line':line,'message':'Empty statement'})
        else: chunk.append((t,line))
    if chunk: p.issues.append({'line':chunk[0][1],'message':'Missing semicolon'})
    custom=set(); pending=[]
    for c in chunks:
        ts=[t for t,_ in c]; line=c[0][1]
        if len(ts)==2 and ts[0]=='type' and re.fullmatch(NAME,ts[1]) and ts[1] not in ('self','default','default_rules'):
            if ts[1] in p.types: p.issues.append({'line':line,'message':'Duplicate type'})
            p.types.add(ts[1]); continue
        if len(ts)==2 and ts[0]=='ability' and re.fullmatch(ABILITY,ts[1]):
            if ts[1] in custom: p.issues.append({'line':line,'message':'Duplicate custom ability'})
            custom.add(ts[1]); p.abilities.add(ts[1]); continue
        pending.append(c)
    if len(p.types)>128:
        p.issues.append({'line':1,'message':'Maximum 128 declared types in this release'}); p.types=set(); return p
    def names(ts,i):
        if i>=len(ts): raise ValueError('Missing type')
        if ts[i]=='{':
            j=ts.index('}',i); vals=ts[i+1:j]; i=j+1
        else: vals=[ts[i]]; i+=1
        if not vals or not all(re.fullmatch(NAME,x) for x in vals): raise ValueError('Unsupported type expression')
        return sorted(set(vals)),i
    for c in pending:
        ts=[t for t,_ in c]; line=c[0][1]; additions=[]
        try:
            if ts[0]!='allow': raise ValueError('Unsupported statement: '+ts[0])
            src,i=names(ts,1); dst,i=names(ts,i)
            if not set(src)<=p.types: raise ValueError('Unknown or unsupported source type')
            if not set(dst)<=p.types|{'self'}: raise ValueError('Unknown or unsupported target type')
            if ts[i]!=':': raise ValueError('Expected class separator')
            kind=ts[i+1]; body=ts[i+2:]
            if body and body[0]=='{':
                if body[-1]!='}': raise ValueError('Unclosed rule body')
                body=body[1:-1]
            if not body: raise ValueError('Empty rule')
            if len(body)>1024: raise ValueError('Rule body exceeds analysis bound')
            if kind=='channel':
                if body!=['connect']: raise ValueError('Only channel connect is supported')
                for s in src:
                    for d in dst:
                        for dom in DOMAINS: additions.append(((s,dom,'channel',s if d=='self' else d),'*'))
            elif kind=='ability':
                if dst!=['self'] and (len(src)!=1 or dst!=src): raise ValueError('Ability target must be self or the same single type')
                domains=DOMAINS if body[0]=='nonroot' else ('root',)
                if body[0]=='nonroot': body=body[1:]
                if not body: raise ValueError('Empty ability list')
                i=0
                while i<len(body):
                    a=body[i]; i+=1
                    if not re.fullmatch(ABILITY,a) or a in ('unlock','noinherit','nonroot','inherit','default'): raise ValueError('Unsupported ability modifier or syntax: '+a)
                    if a not in p.abilities: raise ValueError('Unknown ability: '+a)
                    vals=['*']
                    if i<len(body) and body[i]==':':
                        i+=1; vals=[]
                        while True:
                            v=body[i]; i+=1
                            if a in ('settypeid','channel_connect'):
                                if v not in p.types: raise ValueError('Unknown type in '+a)
                                vals.append(v)
                            elif a=='gain_priv':
                                if v not in p.abilities: raise ValueError('Unsupported gain_priv expression')
                                vals.append(v)
                            else:
                                lo=hi=number(v)
                                if i<len(body) and body[i]=='-':
                                    i+=1
                                    if i>=len(body) or not re.fullmatch(NUM,body[i]): raise ValueError('Open-ended range not supported')
                                    hi=number(body[i]); i+=1
                                if hi<lo: raise ValueError('Reversed range')
                                vals.append((lo,hi))
                            if i>=len(body) or body[i]!=',': break
                            i+=1
                    if a in ('settypeid','channel_connect','gain_priv') and vals==['*']: raise ValueError('Unbounded '+a+' not supported')
                    for s in src:
                        for dom in domains:
                            for v in vals:
                                key=(s,dom,'channel',v) if a=='channel_connect' else (s,dom,'ability',a)
                                additions.append((key,'*' if a=='channel_connect' else v))
            else: raise ValueError('Unsupported permission class: '+kind)
        except (ValueError,IndexError) as e:
            p.issues.append({'line':line,'message':str(e) if isinstance(e,ValueError) else 'Truncated or malformed statement'}); continue
        if len(additions)>8192 or len(p.grants)+len(additions)>8192:
            p.issues.append({'line':line,'message':'Rule expansion exceeds analysis bound'}); break
        for k,v in additions: p.add(k,v,line)
    if not p.types: p.issues.append({'line':1,'message':'No supported type declarations'})
    return p


def covered(v, values):
    values=normalized(values)
    if '*' in values: return True
    if isinstance(v,tuple): return any(isinstance(w,tuple) and w[0]<=v[0] and w[1]>=v[1] for w in values)
    return v in values

def normalized(values):
    if '*' in values:return {'*'}
    numeric=sorted(v for v in values if isinstance(v,tuple)); merged=[]
    for lo,hi in numeric:
        if merged and lo<=merged[-1][1]+1: merged[-1]=(merged[-1][0],max(merged[-1][1],hi))
        else: merged.append((lo,hi))
    return {v for v in values if not isinstance(v,tuple)}|set(merged)
def fmt(v): return list(v) if isinstance(v,tuple) else v
def vals_json(values): return [fmt(v) for v in sorted(normalized(values),key=str)]
def label(k): return '/'.join(k)
def lines(p,k): return sorted({x for s in p.grants.get(k,{}).values() for x in s})

def paths(p):
    out={}
    for dom in DOMAINS:
        graph={t:sorted(v for v in p.values((t,dom,'ability','settypeid')) if v in p.types) for t in p.types}
        for src in sorted(p.types):
            q=deque([(src,[src])]); visited={src}
            while q:
                node,path=q.popleft()
                for nxt in graph[node]:
                    if nxt not in visited:
                        visited.add(nxt); chain=path+[nxt]; out[(src,dom,nxt)]=chain; q.append((nxt,chain))
    return out

def compare(b,c):
    fs=[]
    def add(kind,key,before,after,bl,cl,**extra):
        identity=json.dumps([kind,key,before,after],sort_keys=True)
        fs.append(dict(id='PL-'+digest(identity)[:12],kind=kind,key=list(key),before=before,after=after,baseline_lines=bl,candidate_lines=cl,**extra))
    for k in sorted(set(b.grants)|set(c.grants)):
        bv,cv=normalized(b.values(k)),normalized(c.values(k))
        plus=any(not covered(v,bv) for v in cv); minus=any(not covered(v,cv) for v in bv)
        if plus or minus:
            kind='changed' if plus and minus else 'expanded' if plus and bv else 'added' if plus else 'restricted' if cv else 'removed'
            add(kind,k,vals_json(bv),vals_json(cv),lines(b,k),lines(c,k))
    for t in sorted(b.types^c.types): add('type_added' if t in c.types else 'type_removed',(t,),t in b.types,t in c.types,[],[])
    bp,cp=paths(b),paths(c)
    for k in sorted(set(bp)^set(cp)):
        path=cp.get(k) or bp[k]; p=c if k in cp else b
        evidence=sorted({line for s in path[:-1] for line in lines(p,(s,k[1],'ability','settypeid'))})
        add('new_transition_path' if k in cp else 'removed_transition_path',k,bp.get(k),cp.get(k),[] if k in cp else evidence,evidence if k in cp else [],model='declared settypeid reachability only')
    # Reachable destination grants are modeled potential exposure, not runtime proof.
    def exposure(p, pp):
        by_type={}
        for k in p.grants:
            if k[2]=='ability' and k[3] not in ('settypeid','gain_priv'):
                by_type.setdefault((k[0],k[1]),[]).append(k)
        out={}
        for (src,dom,target),chain in sorted(pp.items()):
            for k in sorted(by_type.get((target,dom),[])):
                out[(src,dom,target,k[3])]=(normalized(p.values(k)),chain)
                if len(out)>8192:return None
        return out
    be,ce=exposure(b,bp),exposure(c,cp)
    if be is not None and ce is not None:
        for k in sorted(ce):
            cv,chain=ce[k]; bv=be.get(k,(set(),None))[0]
            if any(not covered(v,bv) for v in cv):
                pathlines={l for t in chain[:-1] for l in lines(c,(t,k[1],'ability','settypeid'))}
                add('potential_indirect_expansion',k,vals_json(bv),vals_json(cv),lines(b,(k[2],k[1],'ability',k[3])),sorted(pathlines|set(lines(c,(k[2],k[1],'ability',k[3])))),path=chain,model='destination grant along declared type path; runtime feasibility not verified')
    else:
        add('analysis_limit',('indirect_exposure',),None,None,[],[],model='indirect exposure count exceeded bound')
    return fs

OPS={'forbid','require','limit','forbid_path','require_path'}
def validate_contracts(doc,p):
    if not isinstance(doc,dict) or set(doc)!={'version','contracts'} or type(doc['version']) is not int or doc['version']!=1 or not isinstance(doc['contracts'],list) or not doc['contracts'] or len(doc['contracts'])>100: raise ValueError('Expected version 1 and 1–100 contracts')
    seen=set(); out=[]
    for c in doc['contracts']:
        if not isinstance(c,dict) or not {'id','op','subject','domain','name'}<=set(c) or set(c)-{'id','op','subject','domain','kind','name','values','intent'}: raise ValueError('Invalid contract fields')
        if not all(isinstance(c[k],str) for k in ('id','op','subject','domain','name')): raise ValueError('Contract fields must be strings')
        if not re.fullmatch(r'[A-Za-z0-9_-]{1,64}',c['id']) or c['id'] in seen: raise ValueError('Invalid or duplicate contract ID')
        seen.add(c['id']); op=c['op']; name=c['name']
        if op not in OPS or c['subject'] not in p.types or c['domain'] not in DOMAINS: raise ValueError('Unknown operation, subject or domain: '+c['id'])
        if 'intent' in c and (not isinstance(c['intent'],str) or len(c['intent'])>1000): raise ValueError('Invalid intent')
        if op.endswith('_path'):
            if name not in p.types or 'values' in c or 'kind' in c or name==c['subject']: raise ValueError('Invalid path contract')
        else:
            if c.get('kind') not in ('ability','channel') or not re.fullmatch(ABILITY,name): raise ValueError('Invalid grant kind/name')
            if c['kind']=='channel' and name not in p.types: raise ValueError('Unknown channel type')
            if c['kind']=='ability' and (name not in p.abilities or name=='channel_connect'): raise ValueError('Unknown or noncanonical ability; use channel kind for channel_connect')
            if op=='limit' and c['kind']!='ability': raise ValueError('limit requires ability')
            values=c.get('values',['*'])
            if not isinstance(values,list) or not values or len(values)>100: raise ValueError('Invalid contract values')
            for v in values:
                if v=='*': continue
                if isinstance(v,list) and len(v)==2 and all(type(n) is int and 0<=n<=MAX for n in v) and v[0]<=v[1] and c['kind']=='ability' and name not in ('settypeid','gain_priv','channel_connect'): continue
                if isinstance(v,str) and c['kind']=='ability' and ((name=='settypeid' and v in p.types) or (name=='gain_priv' and v in p.abilities)): continue
                raise ValueError('Invalid range or named value')
            if '*' in values and values!=['*']: raise ValueError('Do not combine wildcard with other values')
            if c['kind']=='channel' and values!=['*']: raise ValueError('Channel values must be wildcard')
            if op=='forbid' and values!=['*']: raise ValueError('forbid is whole grant only; use limit for boundaries')
        out.append(c)
    return out

def verify(p,doc):
    cs=validate_contracts(doc,p); pp=paths(p); results=[]
    for c in cs:
        op=c['op']; key=(c['subject'],c['domain'],c.get('kind'),c['name']); evidence=[]
        if op.endswith('_path'):
            actual=pp.get((c['subject'],c['domain'],c['name'])); ok=bool(actual)==(op=='require_path')
            if actual: evidence=sorted({l for s in actual[:-1] for l in lines(p,(s,c['domain'],'ability','settypeid'))})
        else:
            vs=normalized(p.values(key)); actual=vals_json(vs); evidence=lines(p,key); wanted={tuple(v) if isinstance(v,list) else v for v in c.get('values',['*'])}
            if op=='forbid': ok=not vs
            elif op=='require': ok=all(bool(vs) if v=='*' else covered(v,vs) for v in wanted)
            else: ok=all(covered(v,wanted) for v in vs)
        results.append(dict(id=c['id'],status='UNKNOWN' if p.issues else 'PASS' if ok else 'FAIL',actual=actual,lines=evidence,contract=c))
    return results

def assess(baseline,candidate,doc,approved=False):
    b,c=parse(baseline),parse(candidate); issues={'baseline':b.issues,'candidate':c.issues}; errors=[]
    try: results=verify(c,doc)
    except (ValueError,TypeError) as e: results=[]; errors.append(str(e))
    findings=compare(b,c)
    complete=not any(issues.values()) and not errors and not any(f['kind']=='analysis_limit' for f in findings)
    model='BLOCK' if complete and approved is True and any(x['status']=='FAIL' for x in results) else 'PASS' if complete and approved is True and results else 'INCOMPLETE'
    return {'schema':1,'scope':'explicit grants and declared settypeid reachability; not runtime effective privilege','model_status':model,'release_status':'BLOCK' if model=='BLOCK' else 'INCOMPLETE','native_status':'NOT VERIFIED','approved':approved is True,'hashes':{'baseline':digest(baseline),'candidate':digest(candidate),'contracts':digest(json.dumps(doc,sort_keys=True))},'issues':issues,'contract_errors':errors,'contracts':results,'findings':findings,'types':sorted(c.types),'paths':[{'subject':k[0],'domain':k[1],'target':k[2],'path':v} for k,v in sorted(paths(c).items())]}

def correction(baseline,candidate,doc,proposed,approved=False):
    before=assess(baseline,candidate,doc,approved); after=assess(baseline,proposed,doc,approved)
    delta=compare(parse(candidate),parse(proposed)); preserved=[x['id'] for x in before['contracts'] if x['status']=='PASS']; new={x['id']:x['status'] for x in after['contracts']}
    broken=[x for x in preserved if new.get(x)!='PASS']; resolved=[x['id'] for x in before['contracts'] if x['status']=='FAIL' and new.get(x['id'])=='PASS']
    additions=[x['id'] for x in delta if x['kind'] in ('added','expanded','changed','new_transition_path','type_added','potential_indirect_expansion','analysis_limit')]
    return {'before':before,'after':after,'repair_delta':delta,'resolved':resolved,'broken':broken,'new_or_changed_grants':additions,'assessment':'CONTRACTS SATISFIED — REVIEW REQUIRED' if after['model_status']=='PASS' and not broken and resolved and not additions else 'REVIEW REQUIRED'}
