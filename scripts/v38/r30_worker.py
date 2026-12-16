"""Post-selection stress test on a fixed, already measured development family."""
import hashlib
from pathlib import Path
import time

import numpy as np
import scipy
from threadpoolctl import threadpool_limits
from scripts.v37.frozen_stats import draw_weights
from .worker import OUTPUT, ROOT, load, save, sha
from .r25_worker import B, PAIR
from .r27_worker import read_scores, diagnostic
from .projection27 import constructed
from .method28 import choose


def restore_family(cfg):
    scores,records=read_scores(cfg)
    assert len(scores)==180 and set(scores)==set(records)
    path,=ROOT.rglob('r25-index.json')
    old=load(path.parent/'scores25.bin')
    extra=load('extra.json')
    assert extra['order']==load(path)['provenance']['source_order']==cfg['order']
    assert extra['parents']==cfg['parent']
    assert sorted(extra['new'])==cfg['extra_outputs'] and len(extra['new'])==16
    assert not set(extra['new']).intersection(scores)
    w,n,g=draw_weights(np.asarray(old['sources']))
    assert hashlib.sha256(w.astype('<i4').tobytes()).hexdigest()==cfg['weights']
    assert w.shape==(10101,560) and (n,g)==(80,20)
    additions=extra['new']
    switches=choose(load(path.parent/'decisions25.bin')['modulation'])
    assert list(switches)==['rise28','reverse28'] and (switches['rise28']!=switches['reverse28']).all()
    for arm,mask in switches.items():
        assert arm not in additions and arm not in scores
        additions[arm]={k:np.where(mask,old['values']['n100k5'][k],old['values']['h100k5'][k]) for k in PAIR}
    den=w.sum(1)
    for arm,pair in additions.items():
        assert set(pair)==set(PAIR)
        a=np.array([pair[k] for k in PAIR],float)
        assert a.shape==(2,560) and np.isfinite(a).all()
        scores[arm]=np.stack([w@v/den for v in a],axis=1)
        records[arm]=a.reshape(2,n,7).mean(axis=2).T
    assert sorted(scores)==cfg['universe'] and len(scores)==198 and set(scores)==set(records)
    assert set(extra['means'])==set(scores)
    assert all(np.isfinite([row[k] for k in PAIR]).all() for row in extra['means'].values())
    errors={k:max(abs(a[0,j]-extra['means'][arm][k]) for arm,a in scores.items()) for j,k in enumerate(PAIR)}
    assert all(v<=cfg['tolerances'][k] for k,v in errors.items())
    return scores,records,{k:float(v) for k,v in errors.items()}


def calibrate(cfg,scores,records):
    # One maximum for each source resample across all contrasts, including
    # comparisons with other candidates. Directed duplicates do not add noise.
    peak=np.zeros(B)
    restricted=np.zeros(B)
    ref=cfg['reference']
    pairs=0
    grid={}
    floored=0
    for tag,trial in cfg['studies'].items():
        for arm in trial['candidates']:
            assert arm not in grid and arm not in trial['controls']
            controls=[q for q in cfg['universe'] if q!=arm]
            assert len(controls)==197 and set(trial['controls'])<=set(controls)
            old=set(trial['controls'])|{'X'} if tag in ref['studies'] else set()
            scales=[]
            for name in controls:
                x=records[name]-records[arm]
                delta=scores[name][:B+1]-scores[arm][:B+1]
                assert x.shape==(80,2) and np.allclose(x.mean(0),delta[0],atol=1e-12,rtol=0.)
                se=x.std(0,ddof=1)/np.sqrt(80)
                floor=cfg['stats']['scale_floor']
                floored+=int((se<floor).sum())
                scale=np.maximum(se,floor)
                values=(np.abs(delta[1:]-delta[0])/scale).max(1)
                np.maximum(peak,values,out=peak)
                if name in old:
                    np.maximum(restricted,values,out=restricted)
                    pairs+=1
                scales.append(scale)
            grid[arm]=(tag,controls,np.stack(scales))
    assert len(grid)==42 and np.isfinite(peak).all()
    assert sum(len(v[1]) for v in grid.values())==cfg['counting']['directed_pairs']==8274
    critical=float(np.quantile(peak,.95,method='higher'))
    inside=int((peak<=critical).sum())
    assert critical>0 and inside>=9500 and (peak>=restricted).all()
    previous=float(np.quantile(restricted,.95,method='higher'))
    assert pairs==ref['pairs']==3694 and abs(previous-ref['critical'])<=ref['tolerance']
    return grid,dict(critical=critical,within=inside,floored=floored,restricted=previous,
                     restricted_pairs=pairs,increased=int((peak>restricted).sum()),
                     draws_sha256=hashlib.sha256(peak.astype('<f8').tobytes()).hexdigest())


def nesting(small,large,tol):
    for q in ('possible','guaranteed'):
        assert not small['region'][q] or large['region'][q]
    for key in ('lower','upper'):
        a=small['region'][key]
        if a is not None:
            assert large['region'][key] is not None and large['region'][key]<=a+tol
    for a,b in zip([small['point'],*small['omit']],[large['point'],*large['omit']],strict=True):
        assert a is None or (b is not None and b<=a+tol)


def run():
    start=time.monotonic()
    assert Path.cwd()==Path('/kaggle/temp/r30') and OUTPUT.is_dir()
    cfg,lock=load('screen.json'),load('binding.json')
    assert cfg['id']=='r30' and sha('screen.json')==lock['protocol']
    assert all(sha(k)==v for k,v in lock['files'].items())
    assert set(lock['files'])==set(cfg['payload'])|{'extra.json','screen.json','bindings.json'}
    assert all(lock['files'][k]==v for k,v in cfg['payload'].items())
    binding=load('bindings.json')
    assert binding['protocol']==lock['protocol'] and binding['extra']==sha('extra.json')
    assert binding['order']==cfg['order'] and binding['weights']==cfg['weights']
    assert set(binding['parent'])==set(cfg['registrations'])
    assert all(binding['parent'][k]['protocol']==h for k,h in cfg['registrations'].items())
    cfg['parent']=binding['parent']
    cfg['plan']=sha('bindings.json')
    assert cfg['stats']['seed']==42 and cfg['stats']['draws']==B==10000
    count=constructed()
    assert count==18
    scores,records,errors=restore_family(cfg)
    grid,calibration=calibrate(cfg,scores,records)
    idx=[0,*range(B+1,B+81)]
    cases=[]
    tol=cfg['technical']['point_tolerance']
    for arm,(tag,controls,scales) in grid.items():
        center=np.stack([scores[k][idx]-scores[arm][idx] for k in controls],axis=1)
        radius=calibration['critical']*scales
        assert center.shape==(81,197,2) and radius.shape==(197,2)
        base=cfg['studies'][tag]['controls']
        with_input=base if 'X' in base else [*base,'X']
        def subset(names):
            keep=[controls.index(k) for k in names]
            return diagnostic(center[:,keep,:],radius[keep])
        original=subset(base)
        expanded=original if 'X' in base else subset(with_input)
        common=diagnostic(center,radius)
        nesting(original,expanded,tol)
        nesting(expanded,common,tol)
        cases.append(dict(arm=arm,study=tag,original=original,expanded=expanded,common=common,
                          counts=[len(base),len(with_input),len(controls)]))
    positive={k:sorted(v['arm'] for v in cases if v[k]['positive']) for k in ('original','expanded','common')}
    lost=sorted(set(cfg['focus'])-set(positive['common']))
    reasons={v['arm']:('sign' if v['common']['region']['guaranteed'] else 'support')
             for v in cases if v['arm'] in lost}
    assert len(reasons)==len(lost) and sum(v['counts'][1] for v in cases)==4622
    data=dict(stage=cfg['stage'],protocol=lock['protocol'],decision=cfg['decision'],parent=cfg['parent'],
              plan=cfg['plan'],weights=cfg['weights'],seed=42,draws=B,sources=80,clips=560,new_variants=0,
              passed=True,constructed=count,errors=errors,cases=cases,calibration=calibration,positive=positive,
              lost=lost,reasons=reasons,sensitivity=bool(lost))
    assert 0<time.monotonic()-start<3600*cfg['compute']['cpu_hours_max']
    save('result.json',data)
    save('proof.json',dict(protocol=lock['protocol'],revision=lock['revision'],role=data['stage'],
        build=sha('binding.json'),meta=cfg['clean_manifest'],extra=sha('extra.json'),plan=cfg['plan'],gpu=False,numpy=np.__version__,
        scipy=scipy.__version__,weights=cfg['weights'],payload=sha(OUTPUT/'result.json'),elapsed=time.monotonic()-start))


if __name__=='__main__':
    with threadpool_limits(1):
        run()
