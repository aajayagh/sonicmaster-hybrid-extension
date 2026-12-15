"""Technical checks on pre-existing cues and constructed feature vectors only."""
import hashlib
import json
from pathlib import Path
import time

import numpy as np
import scipy
from threadpoolctl import threadpool_limits

from . import frozen_routes as new
from .method07 import route as structure
from .method08 import route as modulation
from .method10 import predict as historical_q
from .original_rank import decisions as original_rank


OUT=Path('/kaggle/working')


def sha(name):
    return hashlib.sha256(Path(name).read_bytes()).hexdigest()


def read(name):
    return json.loads(Path(name).read_bytes())


def save(name,data):
    with (OUT/name).open('x') as f:
        json.dump(data,f,indent=2,allow_nan=False)


def compare(actual,reference,positions=None):
    assert set(actual)==set(reference)
    errors=0
    for key,(mask,recipient) in actual.items():
        want,system=reference[key]
        expected=np.asarray(want,dtype=bool)
        if positions is not None:
            expected=expected[positions]
        assert system==recipient and mask.dtype==np.bool_ and mask.shape==expected.shape
        errors+=int(np.count_nonzero(mask!=expected))
    return errors


def reject(func,*args):
    try:
        func(*args)
    except ValueError:
        return True
    return False


def run():
    start=time.monotonic()
    lock=read('binding.json')
    cfg=read('screen.json')
    assert OUT.is_dir() and cfg['id']=='screen03' and lock['protocol']==sha('screen.json')
    assert all(sha(k)==v for k,v in lock['files'].items())
    assert cfg['clean_manifest']==sha('cues.json')
    assert all(sha(name)==value for name,value in cfg['payload'].items())
    settings=read('settings.json')
    train=read('linear.json')['arms']
    trees=read('models.json')
    data=read('cues.json')
    assert set(data)=={'u','d','change','p0','p1'}
    u,d,change,p0,p1=[np.asarray(data[k],dtype=np.float64) for k in ('u','d','change','p0','p1')]
    assert all(v.shape==(560,) for v in (u,d,change,p0,p1))
    # Compute every local mask before opening the archive of old answers.
    local=new.local_rules(u,d,change,p0,p1,trees,settings)
    expected=read('archives.json')
    assert len(expected)==20 and not any(k.startswith('R') for k in expected)
    expected.update(structure(u,d,settings['r07']))
    expected.update(modulation(u,change,settings['r08']))
    for key,recipient in cfg['threshold_rules'].items():
        level=int(key[1:-2])
        expected[key]=(u<level/100,recipient)
    actual=compare(local,expected)
    assert len(local)==133
    rng=np.random.default_rng(cfg['seed'])
    # Raw 30-dimensional activations are not in the archived validation receipt.
    # Check the feature-to-mask path against the unmodified historical code on
    # constructed features, not on invented audio or performance outcomes.
    raw=rng.standard_normal((560,30))
    raw[:,1]=u
    keys=[f'key-{i:04d}' for i in range(len(u))]
    keep,probs=original_rank(raw,u,train)
    q=historical_q(np.column_stack([u,probs['R0'],probs['R1']]),trees,settings['r10'])
    complete={**expected,**q}
    for name in ('R0_train','R1_train','R1_matched'):
        for k,target in ((0,'M0'),(5,'k05')):
            complete[f'{name}_k{k}']=(keep[name],target)
    computed=new.decisions(keys,u,d,change,raw,train,trees,settings)
    full=compare(computed,complete)
    assert len(computed)==139 and sorted(computed)==cfg['routes']
    # Compare on a deterministic permutation and every registered non-560 length.
    cases=[]
    for size in cfg['sizes']:
        idx=rng.permutation(len(u))[:size]
        ids=[keys[i] for i in idx]
        res=new.decisions(ids,u[idx],d[idx],change[idx],raw[idx],train,trees,settings)
        without_rank={k:v for k,v in res.items() if not k.startswith('R1_matched_')}
        ordinary=compare(without_rank,{k:complete[k] for k in without_rank},idx)
        assert len(without_rank)==137
        # Use an independent Python stable order for the two batch controls.
        coef=train['R1']
        vals=((raw[idx,2:]-np.array(coef['mean']))/np.array(coef['scale']))@np.array(coef['coef'])
        ranked=sorted(range(size),key=lambda i:(float(vals[i]+coef['intercept']),ids[i]))
        target=int(np.count_nonzero(u[idx]<.5))
        chosen=set(ranked[:target])
        failures=0
        for k in ('R1_matched_k0','R1_matched_k5'):
            mask,source=res[k]
            assert source==('M0' if k.endswith('k0') else 'k05')
            failures+=sum(bool(mask[i])!=(i in chosen) for i in range(size))
        cases.append(dict(size=size,pointwise=ordinary,ranked=failures))
    # All scores tied, mixed ordering, coverage selected only by u<0.5.
    ids=['d','b','c','a']
    constant=np.zeros((4,30))
    tied=new.linear_inputs(constant,train)
    rank=new.select_risk(np.asarray([.5,0.,1.,.49]),ids,tied,train)['R1_matched']
    tie=rank.tolist()==[False,True,False,True]
    invalid=dict(empty=reject(new.cues,[],[],[]),
                 utility=reject(new.cues,[1.1],[0],[0]),
                 structure=reject(new.cues,[0],[-1],[0]),
                 nonfinite=reject(new.cues,[0],[0],[np.inf]),
                 shape=reject(new.cues,[0],[0,1],[0]),
                 activations=reject(new.linear_inputs,raw[:,:-1],train),
                 keys=reject(new.select_risk,np.zeros(4),['b','a','a','c'],tied,train))
    passed=bool(actual==full==0 and tie and all(invalid.values()) and
                all(c['pointwise']==c['ranked']==0 for c in cases))
    result=dict(protocol=lock['protocol'],stage='routing_parity',seed=cfg['seed'],sources=80,clips=560,
                archived_local_rules=len(local),constructed_rules=len(computed),archived_mismatches=actual,
                constructed_mismatches=full,cases=cases,tie=tie,invalid=invalid,passed=passed,
                historical_raw_activation_replay=False,performance_scored=False,proposed=None)
    save('result.json',result)
    save('proof.json',dict(protocol=lock['protocol'],build=sha('binding.json'),revision=lock['revision'],
         meta=cfg['clean_manifest'],role='routing_parity',payload=sha(OUT/'result.json'),elapsed=time.monotonic()-start,
         numpy=np.__version__,scipy=scipy.__version__))


if __name__=='__main__':
    with threadpool_limits(1):
        run()
