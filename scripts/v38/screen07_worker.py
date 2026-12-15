"""Constructed parity checks. No audio, project scores or candidate performance."""
from pathlib import Path
import copy
import hashlib
import json
import time

import numpy as np
from threadpoolctl import threadpool_limits
from scripts.v37.frozen_stats import PooledFAD,draw_weights
from .panel_join import JoinedPanel,digest,roster_hash,payload_hash

OUT=Path('/kaggle/working')


def read(name):
    return json.loads(Path(name).read_bytes())


def save(name,record):
    with (OUT/name).open('x') as f:
        json.dump(record,f,indent=2,allow_nan=False)


def sha(name):
    return hashlib.sha256(Path(name).read_bytes()).hexdigest()


def expanded_fad(x,y,w):
    """Independent check using explicitly repeated rows and thin QR factors."""
    a,b=(np.repeat(z,w,axis=0).astype(np.float64) for z in (x,y))
    mx,my=a.mean(0),b.mean(0)
    rx=np.linalg.qr(a-mx,mode='r')
    ry=np.linalg.qr(b-my,mode='r')
    cross=np.linalg.svd(rx@ry.T,compute_uv=False).sum()
    value=np.square(mx-my).sum()+(np.square(rx).sum()+np.square(ry).sum()-2*cross)/(len(a)-1)
    assert np.isfinite(value) and value>=-1e-8
    return max(0.,float(value))


def rejected(call):
    try:
        call()
    except ValueError:
        return True
    raise AssertionError('Malformed fixture accepted')


def fixture(plan,n,rng,config):
    m=7*n
    ids=[f'clip-{i:05d}' for i in range(m)]
    sources=[f'rec-{i%n:03d}' for i in range(m)]
    source_hash=roster_hash(ids,sources)
    key=digest(plan)
    assert key==config['panel_digests'][plan['candidate']]
    masks={}
    for i,(arm,to) in enumerate(plan['routes'].items()):
        # Include degenerate all-keep, all-return and exact duplicate masks.
        choose=(np.full(m,i%2==0,dtype=np.bool_) if i<4 else rng.integers(0,2,m).astype(bool))
        masks[arm]=(choose,to)
    def assemble(decisions,roster=ids,group=sources,panel=plan):
        return JoinedPanel(panel,roster,group,decisions,plan_sha=key,roster_sha=source_hash)
    bound=assemble(masks)
    decision=bound.decision_sha
    # Eight low-dimensional embedding columns and three scalar proxies use a common recipient.
    width=config['width']
    direct={a:rng.standard_normal((m,width+3)) for a in plan['direct']}
    if n==config['sizes'][0]:
        for block in direct.values():
            block[:,width-1]=block[:,0]
    packed={}
    hashes={}
    for arm,values in direct.items():
        order=rng.permutation(m)
        order_ids=[ids[j] for j in order]
        packed[arm]=(order_ids,values[order])
        hashes[arm]=payload_hash(arm,*packed[arm],source_hash,key)
    def align(data,code=decision,expected=hashes):
        return bound.align(data,width+3,expected,code)
    aligned=align(packed)
    for name in plan['arms']:
        data=bound.resolve(aligned,name)
        if name in direct:
            oracle=direct[name]
        else:
            mask,target=masks[name]
            oracle=np.stack([direct[target if take else 'A0'][j] for j,take in enumerate(mask)])
        assert np.array_equal(data,oracle)
    route=config['paired_route']
    assert route==list(masks)[4]
    as_bool,to=masks[route]
    wrong=copy.deepcopy(plan)
    wrong['arms']=wrong['arms'][::-1]
    foreign=assemble(masks)
    changes={'foreign_assembly':rejected(lambda:foreign.resolve(aligned,'A0')),
             'registry':rejected(lambda:assemble(masks,panel=wrong)),
             'ids':rejected(lambda:assemble(masks,ids[::-1])),
             'duplicate':rejected(lambda:assemble(masks,ids[:-1]+ids[:1])),
             'source':rejected(lambda:assemble(masks,group=sources[:-1]+sources[:1])),
             'missing_route':rejected(lambda:assemble({a:v for a,v in masks.items() if a!=route})),
             'non_boolean':rejected(lambda:assemble({**masks,route:(as_bool.astype(int),to)})),
             'recipient':rejected(lambda:assemble({**masks,route:(as_bool,'A0')})),
             'mask_digest':rejected(lambda:align(packed,'x')),
             'missing_direct':rejected(lambda:align({k:v for k,v in packed.items() if k!='M0'})),
             'swapped':rejected(lambda:align({**packed,'A0':packed['M0']})),
             'row_shift':rejected(lambda:align({**packed,'A0':(packed['A0'][0],packed['A0'][1][::-1])})),
             'wrong_width':rejected(lambda:bound.align(packed,width,hashes,decision))}
    bad=packed['A0'][1].copy()
    bad[0,0]=np.nan
    changes['nan']=rejected(lambda:align({**packed,'A0':(packed['A0'][0],bad)}))
    weights,count,groups=draw_weights(sources)
    assert count==n and weights.shape==(10001+n+groups,m)
    assert all(np.array_equal(weights[:,:n],weights[:,j*n:(j+1)*n]) for j in range(1,7))
    assert np.array_equal(weights[10001:10001+n,:n],1-np.eye(n,dtype=int))
    assert np.all(weights[1:10001].sum(axis=1)==m)
    clean=rng.standard_normal((n,width))
    if n==config['sizes'][0]:
        clean[:,-1]=clean[:,0]
    reference=np.tile(clean,(7,1))
    # Exercise the same resampled source rows in both members of the paired difference.
    target=bound.resolve(aligned,plan['candidate'])[:,:width]
    alternate=bound.resolve(aligned,route)[:,:width]
    left,right=(PooledFAD(reference,t) for t in (target,alternate))
    worst=0.
    for w in weights:
        a,b=left(w),right(w)
        x,y=expanded_fad(reference,target,w),expanded_fad(reference,alternate,w)
        worst=max(worst,abs(a-x),abs(b-y),abs((a-b)-(x-y)))
    return dict(panel=key,sources=n,clips=m,systems=len(plan['arms']),direct=len(direct),
                routed=len(masks),weights=len(weights),draws=10000,omissions=n,groups=groups,
                rejected=sorted(changes),worst_drift=worst,passed=worst<=config['tolerance'])


def run():
    start=time.monotonic()
    assert OUT.is_dir()
    spec,lock=read('screen.json'),read('binding.json')
    assert spec['id']=='screen07' and lock['protocol']==sha('screen.json')
    assert all(sha(name)==value for name,value in lock['files'].items())
    assert spec['payload']=={k:v for k,v in lock['files'].items() if k!='screen.json'}
    assert sha('plans.json')==spec['clean_manifest']
    assert spec['draws']==10000 and spec['seed']==42
    rng=np.random.default_rng(spec['seed'])
    cases=[]
    for plan in read('plans.json'):
        for n in spec['sizes']:
            case=fixture(plan,n,rng,spec)
            assert case['rejected']==spec['invalid_cases']
            cases.append(case)
            print('Verified synthetic case',len(cases),flush=True)
    result=dict(stage='panel_parity',protocol=lock['protocol'],seed=spec['seed'],cases=cases,
                constructed_only=True,performance_scored=False,proposed=None,
                passed=all(x['passed'] for x in cases))
    save('result.json',result)
    save('proof.json',dict(protocol=lock['protocol'],revision=lock['revision'],role=result['stage'],
         build=sha('binding.json'),meta=spec['clean_manifest'],gpu=False,numpy=np.__version__,
         payload=sha(OUT/'result.json'),elapsed=time.monotonic()-start))


if __name__=='__main__':
    with threadpool_limits(1):
        run()
