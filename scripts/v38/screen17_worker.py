"""Synthetic test of fresh, keyed policy assignment. No real models or observations."""
import hashlib
import json
from pathlib import Path
import time
import numpy as np
from threadpoolctl import threadpool_limits
from .fresh_panel import Assignments, feature_hash
from .panel_join import digest, roster_hash
from .frozen_routes import decisions

OUT=Path('/kaggle/working')


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def save(name,data):
    with (OUT/name).open('x') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)


def dummy(settings):
    def linear(n):
        # Exact ties for the global R1 sort. The logistic terms are not constant.
        return dict(mean=[0.]*n,scale=[1.]*n,coef=[0.]*n,intercept=0.,
                    log_coef=[1.]+[0.]*(n-1),log_bias=0.,score80=0.)
    def stump(i):
        tree=dict(feature=[i,-1,-1],left=[1,-1,-1],right=[2,-1,-1],
                  value=[0.,-.25,.25],threshold=[.5,0.,0.])
        return dict(init=.5,trees=[tree],rate=1.)
    q=dict(models={'q':stump(0),'a':stump(1)},
           thresholds={k:[level/100 for level in settings['r10']['coverages']] for k in ('q','a','l')})
    return dict(linear={'R0':linear(2),'R1':linear(28)},trees=q)


def fixture(plan,n,rng,spec):
    size=7*n
    half=size//2
    keys=[f'k{i:05d}' for i in range(size)]
    sources=[f's{i//7:04d}' for i in range(size)]
    rows={}
    for i,k in enumerate(keys):
        # Low utilities are in the second half. Global tie-breaking must keep
        # exactly the first half. The incorrect two-shard shortcut does the opposite.
        u=(.5,.75,1.)[i%3] if i<half else (0.,.25,.49)[i%3]
        rows[k]=[u,(i%9)*.025,(-1.,-0.,0.,1.)[i%4],*rng.integers(-1,2,30).tolist()]
    params=dummy(plan['settings'])
    ordered=roster_hash(keys,sources)
    inputs=feature_hash(keys,sources,rows,ordered)
    signature=digest(params)
    seal=spec['panels'][plan['run']]
    def make(p=plan,ids=keys,src=sources,features=rows,weights=params,roster=ordered,expected=inputs):
        return Assignments(p,ids,src,features,weights,plan_sha=seal,roster_sha=roster,
                           feature_sha=expected,parameter_sha=signature)
    panel=make()
    shuffled=rng.permutation(size).tolist()
    ids=[keys[i] for i in shuffled]
    src=[sources[i] for i in shuffled]
    back={k:rows[k] for k in reversed(ids)}
    other=roster_hash(ids,src)
    varied=make(ids=ids,src=src,features=back,roster=other,expected=feature_hash(ids,src,back,other))
    assert panel.signature!=varied.signature and panel.order==varied.order==tuple(keys)
    assert panel.routes==varied.routes
    columns={arm:{keys[j]:(arm,keys[j]) for j in rng.permutation(size)} for arm in panel.direct}
    # The reference calls the old rules in separate shards. All local rules
    # must agree by key. Only the two global ranks are expected to disagree.
    reference={}
    for shard in (keys[:half],keys[half:]):
        order=list(reversed(shard))
        rules=decisions(order,*[[rows[k][i] for k in order] for i in range(3)],
                        [rows[k][3:] for k in order],params['linear'],params['trees'],plan['settings'])
        assert set(rules)==set(plan['legacy'])
        for name,(mask,target) in rules.items():
            reference.setdefault(name,{}).update({k:target if flag else 'A0'
                for k,flag in zip(order,mask,strict=True)})
    mismatches={}
    for arm in panel.arms:
        if arm in reference:
            result=[reference[arm][k] for k in keys]
            changes=sum(a!=b for a,b in zip(result,panel.routes[arm],strict=True))
            if changes:
                mismatches[arm]=changes
            if arm in ('R1_matched_k0','R1_matched_k5'):
                target='M0' if arm.endswith('k0') else 'k05'
                result=[target]*half+['A0']*(size-half)
        elif arm in ('rise28','reverse28'):
            result=['n100k5' if ((rows[k][2]>0)==(arm=='rise28')) else 'h100k5' for k in keys]
        else:
            result=[arm]*size
        expected=tuple(zip(result,keys,strict=True))
        assert panel.resolve(arm,columns,panel.signature)==expected
        assert varied.resolve(arm,columns,varied.signature)==expected
    assert mismatches=={'R1_matched_k0':size,'R1_matched_k5':size}
    rejected=[]
    def reject(label,action):
        try:
            action()
        except (ValueError,TypeError):
            rejected.append(label)
        else:
            raise AssertionError(label)
    first=keys[0]
    def change(row):
        return {**rows,first:row}
    reject('wrong_roster',lambda:make(ids=ids,src=src))
    reject('partial',lambda:make(ids=keys[:half],src=sources[:half],features={k:rows[k] for k in keys[:half]}))
    reject('duplicate',lambda:make(ids=[keys[1],*keys[1:]]))
    reject('label',lambda:make(features=change(rows[first]+[1])))
    reject('boolean',lambda:make(features=change([False,*rows[first][1:]])))
    reject('nonfinite',lambda:make(features=change([float('nan'),*rows[first][1:]])))
    reject('moved_features',lambda:make(features=change(rows[keys[-1]])))
    reject('mask',lambda:make(features={**rows,'R1_matched_k0':[True]*size}))
    reject('foreign_parameters',lambda:make(weights=dict(params,linear={})))
    reject('candidate',lambda:make(p=dict(plan,arms=plan['arms'][::-1])))
    reject('foreign_binding',lambda:varied.resolve('M0',columns,panel.signature))
    reject('missing_direct',lambda:panel.resolve('M0',dict(columns,M0={}),panel.signature))
    reject('unknown',lambda:panel.resolve('not-a-policy',columns,panel.signature))
    def mutate():
        panel.routes['R1_matched_k0']=()
    reject('mutation',mutate)
    assert sorted(rejected)==spec['invalid_cases']
    return dict(run=plan['run'],plan=seal,sources=n,clips=size,direct=len(panel.direct),
                policies=len(panel.arms),routes=len(panel.routes),checked=2*size*len(panel.arms),
                split_disagreements=mismatches,rejected=sorted(rejected),passed=True)


def run():
    start=time.monotonic()
    assert Path.cwd()==Path('/kaggle/temp/screen17') and OUT.is_dir()
    spec,lock=[json.loads(Path(k).read_bytes()) for k in ('screen.json','binding.json')]
    assert spec['id']=='screen17' and lock['protocol']==sha('screen.json')
    assert all(sha(k)==v for k,v in lock['files'].items())
    assert spec['payload']=={k:v for k,v in lock['files'].items() if k!='screen.json'}
    assert spec['clean_manifest']==sha('plans.json') and spec['seed']==42
    plans=json.loads(Path('plans.json').read_bytes())
    assert [p['run'] for p in plans]==['r23','r29']
    rng=np.random.default_rng(spec['seed'])
    cases=[fixture(p,n,rng,spec) for p in plans for n in spec['sizes']]
    save('result.json',dict(stage=spec['stage'],protocol=lock['protocol'],seed=42,cases=cases,
         constructed_only=True,performance_scored=False,proposed=None,passed=all(c['passed'] for c in cases)))
    save('proof.json',dict(protocol=lock['protocol'],revision=lock['revision'],role=spec['stage'],
         build=sha('binding.json'),meta=spec['clean_manifest'],gpu=False,numpy=np.__version__,
         payload=sha(OUT/'result.json'),elapsed=time.monotonic()-start))


if __name__=='__main__':
    with threadpool_limits(1):
        run()
