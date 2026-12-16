"""Fixed-panel bootstrap diagnostic on previously scored pairs. No selection or new systems."""
from pathlib import Path
import hashlib
import time
import numpy as np
import scipy
from threadpoolctl import threadpool_limits

from scripts.v37.frozen_stats import draw_weights
from .worker import ROOT, OUTPUT, load, sha, save
from .r25_worker import PAIR, B, routes
from .projection27 import constructed, height, independent, project


def read_scores(spec):
    manifest,=ROOT.rglob('r25-index.json')
    assert sha(manifest)==spec['clean_manifest']==sha('plans.json')
    assert manifest.read_bytes()==Path('plans.json').read_bytes()
    info=load(manifest)
    folder=manifest.parent
    assert len(info['files'])==29 and all(sha(folder/k)==v for k,v in info['files'].items())
    assert info['provenance']['rounds']==spec['studies_parent']
    rules=routes(load(folder/'decisions25.bin'))
    data=load(folder/'scores25.bin')
    ids=np.asarray(data['sources'])
    assert np.array_equal(ids,np.repeat(np.arange(80),7))
    w,n,g=draw_weights(ids)
    assert hashlib.sha256(w.astype('<i4').tobytes()).hexdigest()==spec['weights']
    assert (n,g,w.shape)==(80,20,(10101,560))
    direct=data['values']
    assert set(direct)==set(spec['direct']) and set(rules)==set(spec['routed'])
    assert len(direct)==41 and len(rules)==139 and not set(direct)&set(rules)
    assert all(target in direct for mask,target in rules.values())
    history=load(folder/'history25.bin')
    assert set(direct)|set(rules)==set(history['points'])|{'X'}
    den=w.sum(axis=1)
    scores={}
    records={}
    for key in [*direct,*rules]:
        if key in rules:
            mask,arm=rules[key]
            arr=[np.where(mask,direct[arm][k],direct['A0'][k]) for k in PAIR]
        else:
            arr=[direct[key][k] for k in PAIR]
        assert np.isfinite(arr).all() and np.shape(arr)==(2,560)
        scores[key]=np.stack([w@np.asarray(a,dtype=float)/den for a in arr],axis=1)
        records[key]=np.asarray(arr,dtype=float).reshape(2,n,7).mean(axis=2).T
        assert np.allclose(records[key].mean(axis=0),scores[key][0],rtol=0,atol=1e-12)
        if key!='X':
            for j,k in enumerate(PAIR):
                assert abs(scores[key][0,j]-history['points'][key][k])<=spec['tolerances'][k]
    return scores,records


def calibrate(spec,scores,records):
    # Store only one standardized maximum per resample across all eleven studies.
    peak=np.zeros(B)
    grid={}
    floored=0
    for name,study in spec['studies'].items():
        controls=study['controls']+['X']
        assert {'A0','M0','X'}<=set(controls) and len(controls)==len(set(controls))
        for candidate in study['candidates']:
            assert candidate not in controls and candidate not in grid
            scales=[]
            for other in controls:
                delta=scores[other][:B+1]-scores[candidate][:B+1]
                source=records[other]-records[candidate]
                se=source.std(axis=0,ddof=1)/np.sqrt(len(source))
                assert np.allclose(source.mean(axis=0),delta[0],atol=1e-12,rtol=0.)
                floor=spec['stats']['scale_floor']
                floored+=int((se<floor).sum())
                scale=np.maximum(se,floor)
                vals=np.abs(delta[1:]-delta[0])/scale
                np.maximum(peak,vals.max(axis=1),out=peak)
                scales.append(scale)
            grid[candidate]=(name,controls,np.stack(scales))
    assert np.isfinite(peak).all() and len(grid)==37
    assert sum(len(names) for _,names,_ in grid.values())==spec['counting']['pairs']
    critical=float(np.quantile(peak,.95,method='higher'))
    assert 0<critical and np.count_nonzero(peak<=critical)>=9500
    return grid,dict(critical=critical,within=int((peak<=critical).sum()),floored=floored,
                     draws_sha256=hashlib.sha256(peak.astype('<f8').tobytes()).hexdigest())


def diagnostic(center,radius):
    out=project(center[0],radius)
    err=independent(center[0],radius,out)
    def at(a):
        level=height(*a.T)
        return -level if level is not None else None
    point=at(center[0])
    assert not out['guaranteed'] or point is not None
    if point is not None:
        assert out['possible'] and point>=out['lower']-1e-9
        assert not out['guaranteed'] or point<=out['upper']+1e-9
    def robust(x):
        return x['guaranteed'] and x['lower']>0.
    omissions=[]
    stable=[]
    for i,values in enumerate(center[1:]):
        omissions.append(at(values))
        # Recenter the full-data radii. These are perturbations, not new intervals.
        if robust(project(values,radius)):
            stable.append(i)
    assert len(omissions)==80
    return dict(point=point,region=out,lp_error=err,positive=robust(out),
                omit=omissions,omit_positive_fixed_width=stable)


def run():
    start=time.monotonic()
    assert Path.cwd()==Path('/kaggle/temp/r27') and OUTPUT.is_dir()
    spec,lock=load('screen.json'),load('binding.json')
    assert spec['id']=='r27' and sha('screen.json')==lock['protocol']
    assert all(sha(k)==v for k,v in lock['files'].items())
    assert spec['payload']=={k:v for k,v in lock['files'].items() if k!='screen.json'}
    assert spec['stats']['seed']==42 and spec['stats']['draws']==B==10000
    count=constructed()
    assert count==18
    scores,records=read_scores(spec)
    grid,diagnostics=calibrate(spec,scores,records)
    idx=[0,*range(B+1,B+81)]
    cases=[]
    for arm,(study,controls,scales) in grid.items():
        a=np.stack([scores[k][idx]-scores[arm][idx] for k in controls],axis=1)
        r=scales*diagnostics['critical']
        assert a.shape==(81,len(controls),2) and controls[-1]=='X'
        base=diagnostic(a[:,:-1],r[:-1])
        plus=diagnostic(a,r)
        for key in ('guaranteed','possible'):
            assert not base['region'][key] or plus['region'][key]
        for key in ('lower','upper'):
            v=base['region'][key]
            if v is not None:
                assert plus['region'][key]<=v+1e-9
        cases.append(dict(study=study,arm=arm,controls=len(controls),base=base,expanded=plus))
    positives=sorted(c['arm'] for c in cases if c['expanded']['positive'])
    lost=sorted(set(spec['original_positive'])-set(positives))
    result=dict(protocol=lock['protocol'],stage=spec['stage'],decision=spec['decision'],
                parent=spec['parent'],passed=True,constructed=count,seed=42,draws=B,
                weights=spec['weights'],sources=80,clips=560,new_variants=0,cases=cases,
                calibration=diagnostics,positive=positives,lost=lost,sensitivity=bool(lost))
    assert 0<time.monotonic()-start<3600*spec['compute']['cpu_hours_max']
    save('result.json',result)
    save('proof.json',dict(protocol=lock['protocol'],revision=lock['revision'],role=result['stage'],
         build=sha('binding.json'),meta=spec['clean_manifest'],gpu=False,numpy=np.__version__,
         scipy=scipy.__version__,weights=spec['weights'],payload=sha(OUTPUT/'result.json'),
         elapsed=time.monotonic()-start))


if __name__=='__main__':
    with threadpool_limits(1):
        run()
