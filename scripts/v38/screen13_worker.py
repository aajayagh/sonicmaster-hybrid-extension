"""R26 constructed test. One X table supplies both the comparator and every denominator."""
import time
import hashlib
import json
from pathlib import Path
from copy import deepcopy
import numpy as np
from threadpoolctl import threadpool_limits
from scripts.v36.summarize_scores import GUARDS,REVERB
from scripts.v37.frozen_stats import draw_weights,interval
from .panel_join import JoinedPanel,digest,roster_hash
from .attribute_panel import schema,verify_rows,AttributePanel
from .input_attribute_panel import InputAttributePanel,verify_input_role

OUT=Path('/kaggle/working')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(name,record):
    with (OUT/name).open('x') as f:
        json.dump(record,f,indent=2,allow_nan=False)


def fixture(plan,n,rng,cfg):
    m=7*n
    ids=[f'c{i:05d}' for i in range(m)]
    sources=[f'g{i%n:03d}' for i in range(m)]
    roster=roster_hash(ids,sources)
    key=plan['candidate']
    assert digest(plan)==cfg['panel_digests'][key]
    decisions={k:(rng.integers(0,2,m).astype(bool),v) for k,v in plan['routes'].items()}
    panel=JoinedPanel(plan,ids,sources,decisions,plan_sha=digest(plan),roster_sha=roster)
    sealed=panel.decision_sha
    # Create the outcome-only domain strictly after assignment. A reverb-only
    # clip intentionally has no attribute error at all.
    tags={}
    for i,k in enumerate(ids):
        selected=[tag for j,tag in enumerate(GUARDS) if j>=5 and (i+j)%7==0]
        if i<9:selected.append(GUARDS[1])
        if i<10:selected.append(GUARDS[2])
        if i%n in (0,1):selected.append(GUARDS[3])
        if i%n==2:selected.append(GUARDS[4])
        tags[k]=selected if selected and i<m-1 else ['small']
    expected,sig=schema(ids,sources,tags,GUARDS,REVERB,roster_sha=roster)
    values={}
    for a in panel.direct:
        bykey={}
        for j in rng.permutation(m):
            k=ids[j]
            row={t:int(rng.integers(1,30)) for t in expected[k]}
            if GUARDS[2] in row:
                row[GUARDS[2]]=20 if a=='X' else 1 if a==key else 0
            if GUARDS[3] in row and a=='X':
                row[GUARDS[3]]=int(j%n==0)
            bykey[k]=row
        values[a]=bykey
    def hashes(data):
        return {a:verify_rows(a,v,expected,schema_sha=sig)[1] for a,v in data.items()}
    manifest=hashes(values)
    def load(v,labels=tags,binding=sealed,marks=manifest):
        return InputAttributePanel(panel,sources,labels,v,manifest=marks,decision_sha=binding,schema_sha=sig)
    bank=load(values)
    count=0
    def oracle(arm,tag):
        mask,selected=decisions.get(arm,(None,arm))
        return [values[selected if mask is None or mask[i] else 'A0'][k][tag]
                for i,k in enumerate(ids) if tag in tags[k]]
    for name in panel.arms:
        for tag in GUARDS:
            assert bank.values(name,tag)==oracle(name,tag)
            count+=1
    assert not bank.support[GUARDS[0]]
    worst=0.
    inspected=0
    for a in ('X','A0','M0','direct26','linear26',key,cfg['paired_route']):
        for t in GUARDS:
            r=bank.measure(a,t)
            ind=[i for i,k in enumerate(ids) if t in tags[k]]
            assert r['n']==len(ind) and r['eligible']==(len(ind)>=10)
            inspected+=1
            if not ind:
                assert r['guard'] is None and r['status']=='absent' and not r['violated']
                continue
            group=[sources[i] for i in ind]
            order=sorted(set(group))
            ex,es,ey=(oracle(k,t) for k in ('X','A0',a))
            # Compare clip weights to aggregation by source followed by resampling.
            totals=np.array([[sum(x for x,s in zip(ex,group) if s==k),
                              sum(y-z for y,z,s in zip(ey,es,group) if s==k)] for k in order])
            weights,ns,groups=draw_weights(order)
            den,num=(weights@totals).T
            vv=np.divide(num,den,out=np.full(len(num),np.nan),where=den>0)
            assert ns==r['sources'] and len(weights)==10001+ns+groups
            assert r['undefined']==int((den[1:10001]==0).sum())
            assert r['violated']==bool(len(ind)>=10 and vv[0]>.05)
            worst=max(worst,abs(r['guard']-vv[0]))
            missing=flips=0
            for j,k in enumerate(order):
                v=vv[10001+j]
                if not np.isfinite(v):
                    missing+=1
                    assert r['leave_source_out'][k] is None
                else:
                    flips+=int((v>.05)!=(vv[0]>.05))
                    worst=max(worst,abs(r['leave_source_out'][k]-v))
            assert (missing,flips)==(r['loo_undefined'],r['flips'])
            ci=None if missing or ns<3 else interval(vv,ns,groups,False)['ci95']
            if ci is None:
                assert r['ci95'] is None
            else:
                worst=max(worst,*[abs(u-v) for u,v in zip(ci,r['ci95'],strict=True)])
            if t==GUARDS[2] and a==key:assert r['guard']==.05 and not r['violated']
            if t==GUARDS[3]:assert missing==1 and r['undefined']>0
    rejected=[]
    def reject(label,fn):
        try:
            fn()
        except ValueError:
            rejected.append(label)
        else:
            raise AssertionError(label)
    reject('decision',lambda:load(values,binding='wrong'))
    wrong=deepcopy(tags)
    wrong[ids[-1]]=[GUARDS[0]]
    reject('tags',lambda:load(values,labels=wrong))
    t=GUARDS[2]
    for label,invalid in [('missing',None),('nan',float('nan')),('negative',-1),('bool',False),('changed',99)]:
        bad=deepcopy(values)
        row=bad[key][ids[0]]
        if invalid is None:del row[t]
        else:row[t]=invalid
        reject(label,lambda:load(bad))
    bad=deepcopy(values)
    bad[key][ids[-1]][t]=0
    reject('inactive',lambda:load(bad))
    bad=deepcopy(values)
    for k in ids[:10]:bad['X'][k][t]=0
    reject('zero_denominator',lambda:load(bad,marks=hashes(bad)).measure(key,t))
    reject('legacy',lambda:AttributePanel(panel,sources,tags,values,manifest=manifest,decision_sha=sealed,schema_sha=sig))
    altered=dict(values)
    del altered['X']
    reject('missing_input',lambda:load(altered,marks=hashes(altered)))
    altered=dict(values,X_copy=values['X'])
    reject('duplicate_input',lambda:load(altered,marks=hashes(altered)))
    altered=dict(values,X=values['A0'])
    reject('substitute_input',lambda:load(altered))
    reject('input_as_candidate',lambda:verify_input_role(
        [v for v in plan['arms'] if v!='X']+['X'],panel.direct,plan['routes'],values,manifest))
    reject('input_as_recipient',lambda:verify_input_role(
        panel.arms,panel.direct,{**plan['routes'],cfg['paired_route']:'X'},values,manifest))
    previous=bank.values('X',t)
    values['X'][ids[0]][t]=0
    assert bank.values('X',t)==previous and bank.measure('X',t)['guard']==1.
    assert sorted(rejected)==cfg['invalid_cases'] and sealed==panel.decision_sha
    return dict(panel=digest(plan),sources=n,clips=m,systems=len(panel.arms),routes=len(decisions),
                fields_checked=count,ratios_checked=inspected,draws=10000,input_columns=1,immutable=True,
                sizes=[len(bank.support[t]) for t in GUARDS[:5]],rejected=sorted(rejected),
                worst=float(worst),passed=bool(worst<=cfg['tolerance']))


def run():
    start=time.monotonic()
    assert OUT.is_dir()
    spec,lock=[json.loads(Path(k).read_bytes()) for k in ('screen.json','binding.json')]
    assert spec['id']=='screen13' and lock['protocol']==sha('screen.json')
    assert all(sha(k)==v for k,v in lock['files'].items())
    assert spec['payload']=={k:v for k,v in lock['files'].items() if k!='screen.json'}
    assert sha('plans.json')==spec['clean_manifest']
    assert spec['draws']==10000 and spec['seed']==42
    rng=np.random.default_rng(spec['seed'])
    cases=[fixture(p,n,rng,spec) for p in json.loads(Path('plans.json').read_bytes()) for n in spec['sizes']]
    result=dict(stage=spec['stage'],protocol=lock['protocol'],seed=spec['seed'],cases=cases,
                constructed_only=True,performance_scored=False,proposed=None,passed=all(v['passed'] for v in cases))
    save('result.json',result)
    save('proof.json',dict(protocol=lock['protocol'],revision=lock['revision'],role=result['stage'],
         build=sha('binding.json'),meta=spec['clean_manifest'],gpu=False,numpy=np.__version__,
         payload=sha(OUT/'result.json'),elapsed=time.monotonic()-start))


if __name__=='__main__':
    with threadpool_limits(1):
        run()
