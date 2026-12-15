"""Private numerical contract tests on constructed arrays. No audio, fitted estimator or cohort."""
import hashlib
from itertools import combinations
import json
from pathlib import Path
import time

import numpy as np
import scipy
from threadpoolctl import threadpool_limits

from scripts.v37.frozen_stats import draw_weights
from .worker07 import matrix_hash
from .fixed_slope import corroborate, digest_order, from_development
from .reference_match import match

OUT=Path('/kaggle/working')
CONTROLS=['A0','M0','C']
TARGET='toy'
SEED=42


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def encode(obj):
    return json.dumps(obj,sort_keys=True,separators=(',',':')).encode()


def save(name,record):
    with (OUT/name).open('x') as stream:
        json.dump(record,stream,indent=2,allow_nan=False)


def interval_fixture(level=0.):
    # An exact slope of -1/2, no real measurements or evidence files.
    record=dict(version='fixture',technical=dict(passed=True),decision=dict(proposed=TARGET,
        eligible=[TARGET]),gates={TARGET:dict(passed=True)},systems={
        'A0':dict(pq=-1.,ssim=.75),'M0':dict(pq=1.,ssim=-.25),
        TARGET:dict(pq=level,ssim=.5)},matched={TARGET:dict(simple=dict(supported=True,
        conservative_lower=.1,mixture=dict(left='M0',right='A0')))})
    raw=encode(record)
    plan=from_development(raw,dict(run_id='fixture',alternatives=[TARGET],control_names=CONTROLS))
    return plan,hashlib.sha256(raw).hexdigest()


def series(n,rng,variant,plan,ref):
    sources=[f's{i:03d}' for i in range(n) for _ in range(7)]
    order=sorted(set(sources))
    keys=[f'x{i:04d}' for i in range(len(sources))]
    weights,count,groups=draw_weights(sources)
    assert n==count and weights.shape==(10001+n+groups,len(keys))
    means=weights/weights.sum(1,keepdims=True)
    # Use binary-exact endpoints and small continuous perturbations.
    template={'A0':(-1.,.75),'M0':(1.,-.25),'C':(.125,.10),TARGET:(0.,.5)}
    if variant=='negative':
        template[TARGET]=(0.,.0)
    elif variant=='outside':
        template[TARGET]=(1.5,.5)
    elif variant=='switch':
        template['C']=(.125,.375)
    elif variant=='flat':
        template[TARGET]=(0.,.625)
    z={}
    for arm,(p,s) in template.items():
        if variant=='flat':
            z[arm]={'pq':np.full(len(weights),p),'ssim':np.full(len(weights),s)}
        else:
            z[arm]={'pq':means@(p+rng.normal(0,.006,len(sources))),
                    'ssim':means@(s+rng.normal(0,.006,len(sources)))}
    gap=match(TARGET,CONTROLS,z,order,1)
    reg=dict(stage='independent_confirmation',candidate=TARGET,control_names=CONTROLS,
             secondary_linear=plan,development_result_sha256=ref,ordered_clips_sha256=digest_order(keys),
             source_sequence_sha256=hashlib.sha256(encode(sources)).hexdigest(),sources=n,draws=10000,seed=SEED)
    signature=matrix_hash(weights)
    result=corroborate(reg,keys,sources,z,gap,signature)
    statuses=dict(positive='corroborated',switch='corroborated',negative='inconclusive',
                  outside='inconclusive',flat='inconclusive')
    assert result['secondary_only'] and result['status']==statuses[variant]
    assert all(v['interval']['valid_draws']==10000 for v in result['contrasts'].values())
    # Independent check on every resample and omission, with either ordering of each pair.
    pc,sc=z[TARGET]['pq'],z[TARGET]['ssim']
    lower=np.min(np.stack([(sc-z[j]['ssim'])+.5*(pc-z[j]['pq']) for j in CONTROLS]),0)
    assert abs(result['minimum']-lower[0])<=1e-12
    checked=0
    for a,b in combinations(CONTROLS,2):
        pa,pb=z[a]['pq'],z[b]['pq']
        valid=((pa<=pc)&(pc<=pb))|((pb<=pc)&(pc<=pa))
        w=(pc[valid]-pa[valid])/(pb[valid]-pa[valid])
        actual=sc[valid]-(1.-w)*z[a]['ssim'][valid]-w*z[b]['ssim'][valid]
        assert np.all(actual+1e-12>=lower[valid])
        checked+=int(valid.sum())
    assert (checked==0)==(variant=='outside')
    if variant=='switch':
        assert 'C' in (gap['mixture']['left'],gap['mixture']['right'])
    errors={}
    if variant=='positive':
        for label,change in (
            ('roster',dict(control_names=CONTROLS[::-1])),('seed',dict(seed=0)),
            ('cohort',dict(ordered_clips_sha256='1'*64)),('source',dict(source_sequence_sha256='0'*64)),
            ('binding',dict(development_result_sha256='1'*64)),('weights',{})):
            try:
                corroborate({**reg,**change},keys,sources,z,gap,signature if label!='weights' else '0'*64)
            except ValueError:
                errors[label]=True
            else:
                raise AssertionError('changed metadata was accepted')
    return dict(sources=n,clips=len(keys),case=variant,inequalities=checked,rejected_changes=errors,passed=True)


def run():
    start=time.monotonic()
    config=json.loads(Path('screen.json').read_bytes())
    lock=json.loads(Path('binding.json').read_bytes())
    assert OUT.is_dir() and config['id']=='screen05' and lock['protocol']==sha('screen.json')
    assert config['payload']=={k:v for k,v in lock['files'].items() if k!='screen.json'}
    assert all(sha(k)==v for k,v in lock['files'].items())
    plan,ref=interval_fixture()
    assert plan['low']=='A0' and plan['high']=='M0' and float.fromhex(plan['slope_hex'])==-.5
    assert interval_fixture(-1.)[0] is None and interval_fixture(1.)[0] is None
    rng=np.random.default_rng(SEED)
    cases=[series(n,rng,k,plan,ref) for n in config['sizes'] for k in config['cases']]
    save('result.json',dict(stage='linear_parity',seed=SEED,protocol=lock['protocol'],passed=True,
         constructed_only=True,performance_scored=False,proposed=None,cases=cases))
    save('proof.json',dict(protocol=lock['protocol'],role='linear_parity',revision=lock['revision'],
         build=sha('binding.json'),payload=sha(OUT/'result.json'),meta=config['clean_manifest'],
         elapsed=time.monotonic()-start,numpy=np.__version__,scipy=scipy.__version__,gpu=False))


if __name__=='__main__':
    with threadpool_limits(1):
        run()
