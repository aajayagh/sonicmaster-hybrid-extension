"""Constructed R28 assignment tests only. The process has no data sources or internet."""
from pathlib import Path
import hashlib
import json
import time

import numpy as np
from threadpoolctl import threadpool_limits
from scripts.v36.summarize_scores import GUARDS,REVERB
from scripts.v37.frozen_stats import draw_weights,interval
from .attribute_panel import schema,verify_rows
from .panel_join import digest,plan_check,payload_hash,roster_hash
from .switch_panel import SwitchPanel,SwitchErrors,scope,cue_digest
from .method28 import constructed

OUT=Path('/kaggle/working')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(name,data):
    with (OUT/name).open('x') as f:
        json.dump(data,f,indent=2,allow_nan=False)


def fixture(plan,n,rng,cfg):
    m=n*7
    ids=[f'c{i:04d}' for i in range(m)]
    sources=[f'g{i%n:03d}' for i in range(m)]
    roster=roster_hash(ids,sources)
    seal=digest(plan)
    assert seal==cfg['panel_digests']['rise28']
    changes=[(-1.,-0.,0.,1.,2.,-2.,.5)[i%7] for i in range(m)]
    q={ids[i]:changes[i] for i in rng.permutation(m)}
    signature=cue_digest(ids,q,roster)
    choices={k:(rng.integers(0,2,m).astype(bool),v) for k,v in plan['routes'].items()}
    def assemble(cues=q,decisions=choices):
        return SwitchPanel(plan,ids,sources,decisions,cues,plan_sha=seal,roster_sha=roster,cue_sha=signature)
    panel=assemble()
    frozen=panel.decision_sha
    def oracle(name,i):
        if name in ('rise28','reverse28'):
            median=(changes[i]>0) if name=='rise28' else (changes[i]<=0)
            return 'n100k5' if median else 'h100k5'
        if name in choices:
            mask,target=choices[name]
            return target if mask[i] else 'A0'
        return name
    # Direct rows deliberately have conflicting locations. Every arm gets a different order.
    direct,columns,hashes={},{},{}
    for j,name in enumerate(panel.direct):
        matrix=rng.normal(size=(m,9))
        matrix[:,0]=j
        matrix[:,1]=np.arange(m)
        direct[name]=matrix
        order=rng.permutation(m)
        columns[name]=[ids[i] for i in order],matrix[order]
        hashes[name]=payload_hash(name,*columns[name],roster,seal)
    block=panel.align(columns,9,hashes,frozen)
    for arm in panel.arms:
        assert np.array_equal(panel.resolve(block,arm),np.stack([direct[oracle(arm,i)][i] for i in range(m)]))
    # Introduce sparse attribute labels and errors only after sealing the choices.
    labels={}
    for i,key in enumerate(ids):
        tags=[g for j,g in enumerate(GUARDS) if j>=4 and (i+j)%5==0]
        if i<9:tags.append(GUARDS[1])
        if i<10:tags.append(GUARDS[2])
        if i%n in (0,1):tags.append(GUARDS[3])
        labels[key]=tags if tags and i!=m-1 else ['small']
    valid,tagsha=schema(ids,sources,labels,GUARDS,REVERB,roster_sha=roster)
    values={}
    marks={}
    for a in panel.direct:
        records={}
        for j in rng.permutation(m):
            row={g:int(rng.integers(1,30)) for g in valid[ids[j]]}
            if GUARDS[2] in row:
                row[GUARDS[2]]=20 if a=='X' else int(a in ('n100k5','h100k5'))
            if GUARDS[3] in row and a=='X':
                row[GUARDS[3]]=int(j%n==0)
            records[ids[j]]=row
        values[a]=records
        marks[a]=verify_rows(a,records,valid,schema_sha=tagsha)[1]
    def bind(cols=values,decision=frozen):
        return SwitchErrors(panel,sources,labels,cols,manifest=marks,decision_sha=decision,schema_sha=tagsha)
    bank=bind()
    def lookup(arm,tag):
        return [values[oracle(arm,i)][k][tag] for i,k in enumerate(ids) if tag in labels[k]]
    count=0
    for arm in panel.arms:
        for tag in GUARDS:
            assert bank.values(arm,tag)==lookup(arm,tag)
            count+=1
    worst=0.
    ratios=0
    for arm in ('rise28','reverse28'):
        for tag in GUARDS:
            ratios+=1
            a=bank.measure(arm,tag)
            positions=[i for i,k in enumerate(ids) if tag in labels[k]]
            assert len(positions)==a['n'] and a['eligible']==(len(positions)>=10)
            if not positions:
                assert a['status']=='absent' and a['guard'] is None
                continue
            group=[sources[i] for i in positions]
            order=sorted(set(group))
            x,s,y=[lookup(k,tag) for k in ('X','A0',arm)]
            totals=np.array([[sum(v for v,g in zip(x,group) if g==k),
                              sum(c-b for c,b,g in zip(y,s,group) if g==k)] for k in order])
            w,ns,ng=draw_weights(order)
            den,num=(w@totals).T
            v=np.divide(num,den,out=np.full(len(den),np.nan),where=den>0)
            assert ns==a['sources'] and len(w)==10001+ns+ng
            assert a['undefined']==int((den[1:10001]==0).sum())
            assert a['violated']==bool(len(group)>=10 and v[0]>.05)
            worst=max(worst,abs(a['guard']-v[0]))
            for i,key in enumerate(order):
                u=v[10001+i]
                if np.isfinite(u):
                    worst=max(worst,abs(a['leave_source_out'][key]-u))
                else:
                    assert a['leave_source_out'][key] is None
            ci=None if a['loo_undefined'] or ns<3 else interval(v,ns,ng,False)['ci95']
            if ci is None:
                assert a['ci95'] is None
            else:
                worst=max(worst,*[abs(l-r) for l,r in zip(ci,a['ci95'],strict=True)])
            if tag==GUARDS[2]:
                assert a['guard']==.05 and not a['violated']
            if tag==GUARDS[3]:
                assert a['loo_undefined']==1 and a['undefined']>0
    rejected=[]
    def reject(label,action):
        try:
            action()
        except ValueError:
            rejected.append(label)
        else:
            raise AssertionError(label)
    reject('legacy',lambda:plan_check(plan,seal))
    wrong=dict(plan,endpoints=['n100k5','A0'])
    reject('fallback',lambda:scope(wrong,digest(wrong)))
    wrong=dict(plan,endpoints=['h100k5','n100k5'])
    reject('reversed',lambda:scope(wrong,digest(wrong)))
    wrong=dict(plan,switches=['rise28','rise28'])
    reject('duplicate',lambda:scope(wrong,digest(wrong)))
    reject('cue_change',lambda:assemble(dict(q,c0000=12.)))
    reject('cue_invalid',lambda:assemble(dict(q,c0000=float('nan'))))
    reject('mask_injection',lambda:assemble(decisions=dict(choices,rise28=(np.zeros(m,dtype=bool),'n100k5'))))
    reject('decision',lambda:bind(decision='other'))
    reject('cross_panel',lambda:assemble().resolve(block,'rise28'))
    reject('missing_error',lambda:bind({k:v for k,v in values.items() if k!='h100k5'}))
    reject('wrong_block',lambda:panel.align(columns,8,hashes,frozen))
    reject('reopen',lambda:panel.routes['rise28'][0].setflags(write=True))
    corrupt=dict(columns)
    corrupt['n100k5']=columns['h100k5']
    reject('row_alias',lambda:panel.align(corrupt,9,hashes,frozen))
    saved=bank.values('rise28',GUARDS[2])
    values['h100k5'][ids[0]][GUARDS[2]]=100
    reject('error_change',lambda:bind())
    q[ids[0]]=1.
    assert bank.values('rise28',GUARDS[2])==saved and panel.decision_sha==frozen
    assert np.array_equal(panel.resolve(block,'rise28')[0],direct['h100k5'][0])
    assert sorted(rejected)==cfg['invalid_cases']
    return dict(panel=seal,sources=n,clips=m,systems=len(panel.arms),routes=len(panel.routes),
                direct=len(panel.direct),fields=count,ratios=ratios,draws=10000,immutable=True,
                sparse=[len(bank.support[g]) for g in GUARDS[:4]],rejected=sorted(rejected),
                worst=float(worst),passed=bool(worst<=cfg['tolerance']))


def run():
    start=time.monotonic()
    assert Path.cwd()==Path('/kaggle/temp/screen14') and OUT.is_dir()
    spec,lock=[json.loads(Path(k).read_bytes()) for k in ('screen.json','binding.json')]
    assert spec['id']=='screen14' and lock['protocol']==sha('screen.json')
    assert all(sha(k)==v for k,v in lock['files'].items())
    assert spec['payload']=={k:v for k,v in lock['files'].items() if k!='screen.json'}
    assert spec['clean_manifest']==sha('plans.json') and spec['draws']==10000 and spec['seed']==42
    plan,=json.loads(Path('plans.json').read_bytes())
    assert constructed()
    rng=np.random.default_rng(spec['seed'])
    cases=[fixture(plan,n,rng,spec) for n in spec['sizes']]
    result=dict(stage=spec['stage'],protocol=lock['protocol'],seed=42,cases=cases,
                constructed_only=True,performance_scored=False,proposed=None,passed=all(c['passed'] for c in cases))
    save('result.json',result)
    save('proof.json',dict(protocol=lock['protocol'],revision=lock['revision'],role=result['stage'],
         build=sha('binding.json'),meta=spec['clean_manifest'],gpu=False,numpy=np.__version__,
         payload=sha(OUT/'result.json'),elapsed=time.monotonic()-start))


if __name__=='__main__':
    with threadpool_limits(1):
        run()
