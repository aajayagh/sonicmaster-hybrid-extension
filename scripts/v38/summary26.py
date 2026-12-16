"""Kaggle-only paired evaluation using the registered R25 historical policy roster."""
import hashlib
from pathlib import Path
import time
import numpy as np
import scipy
from threadpoolctl import threadpool_limits

from scripts.v36.summarize_scores import GUARDS
from scripts.v37.paired import guard, draw_weights, PooledFAD
from .r25_worker import array, routes, paired, hull_point, constructed
from .summary import match, flags
from .worker import ROOT, OUTPUT, sha, load, save

ARMS=('direct26','linear26','blend26')
B=10000


def tables(spec,lock):
    first,=ROOT.rglob('r25-index.json')
    second,=ROOT.rglob('r26-index.json')
    assert first.parent!=second.parent
    assert sha(first)==spec['inputs']['r25_manifest']==sha('plans.json')
    assert sha(second)==lock['manifest']==sha('exports26.json')
    for file,count in [(first,29),(second,4)]:
        info=load(file)
        assert len(info['files'])==count
        assert all(sha(file.parent/name)==digest for name,digest in info['files'].items())
    assert load(second)['protocol']==lock['protocol']
    assert load(second)['render']==lock['render']
    anchor=first.parent
    masks=routes(load(anchor/'decisions25.bin'))
    frozen=load(anchor/'scores25.bin')
    history=load(anchor/'history25.bin')
    fresh=load(second.parent/'scores26.bin')
    assert fresh['order']==load(first)['provenance']['source_order']
    assert tuple(sorted(fresh['values']))==tuple(sorted(ARMS))
    assert set(frozen['values']).isdisjoint(fresh['values'])
    assert not set(masks)&set(ARMS)
    frozen['values'].update(fresh['values'])
    return anchor,second.parent,frozen,masks,history


def evaluate_fad(scores,old,new,w):
    clean=array(old/'clean25.bin')
    assert clean.shape==(560,512) and np.isfinite(clean).all()
    for name in ('A0','M0'):
        values=np.full(len(w),np.nan)
        seen=np.zeros(len(w),dtype=int)
        for i in range(8):
            idx=array(old/f'part{i}-indices.bin')
            assert idx.tolist()==(([0] if not i else [])+list(range(i*1250+1,(i+1)*1250+1))
                                 +(list(range(10001,len(w))) if i==7 else []))
            seen[idx]+=1
            values[idx]=array(old/f'part{i}-{name}.bin')
        assert (seen==1).all() and np.isfinite(values).all()
        scores[name]['fad_clap']=values
    for name in ARMS:
        z=array(new/(name+'.bin'))
        assert z.shape==clean.shape and np.isfinite(z).all()
        fad=PooledFAD(clean,z)
        values=np.asarray([fad(row) for row in w])
        assert np.isfinite(values).all() and (values>=0).all()
        scores[name]['fad_clap']=values


def compare(arm,controls,scores,n):
    assert arm not in controls and len(set(controls))==len(controls)
    item=match(arm,controls,scores,list(range(n)),1)
    x=scores[arm]['pq'][0]
    ref=hull_point(scores,controls,x)
    if ref is None:
        assert item['estimate'] is None
    else:
        assert abs(scores[arm]['ssim'][0]-ref-item['estimate'])<=1e-9
    return item


def run():
    start=time.monotonic()
    assert Path.cwd()==Path('/kaggle/temp/r26') and OUTPUT.is_dir()
    cfg=load('spec26.json')
    lock=load('lock26.json')
    assert lock['role']=='summary' and lock['protocol']==sha('spec26.json')
    assert cfg['run_id']=='r26' and cfg['renders']==list(ARMS) and cfg['alternatives']==['blend26']
    assert all(sha(name)==digest for name,digest in lock['files'].items())
    assert constructed()
    old,new,data,masks,history=tables(cfg,lock)
    src=np.asarray(data['sources'])
    assert np.array_equal(src,np.repeat(np.arange(80),7))
    w,n,g=draw_weights(src)
    weights=hashlib.sha256(w.astype('<i4').tobytes()).hexdigest()
    assert weights==cfg['weights'] and w.shape==(10101,560) and (n,g)==(80,20)
    values=data['values']
    den=w.sum(1)
    scores={}
    for name in [*values,*masks]:
        if name in masks:
            use,target=masks[name]
            assert target not in ARMS
            cols={k:np.where(use,values[target][k],values['A0'][k]) for k in ('pq','ssim')}
        else:
            cols={k:v for k,v in values[name].items() if k in ('pq','ssim','kl1000')}
        assert all(len(a)==560 and np.isfinite(a).all() for a in cols.values())
        scores[name]={k:w@np.asarray(a,dtype=float)/den for k,a in cols.items()}
    roster=cfg['control_names']
    assert set(scores)==set(roster)|{'blend26'} and len(roster)==182 and len(scores)==183
    assert roster[-3:]==['X','direct26','linear26'] and set(roster[:-3])==set(history['points'])
    errors={k:max(abs(float(scores[a][k][0])-v[k]) for a,v in history['points'].items())
            for k in ('pq','ssim')}
    assert all(value<=cfg['tolerances'][k] for k,value in errors.items())
    evaluate_fad(scores,old,new,w)
    base=['X','A0','M0']
    systems={a:{k:float(v[0]) for k,v in scores[a].items()} for a in [*base,*ARMS]}
    for a in base:
        for k,metric in systems[a].items():
            assert abs(metric-history['metrics'][a][k])<=cfg['tolerances'][k]
    tags=data['tags']
    assert len(tags)==560 and list(GUARDS)==cfg['guard_order']
    guards,gates,leave={},{},{}
    for name in [*base,*ARMS]:
        group={}
        for t in GUARDS:
            idx=[i for i,row in enumerate(tags) if t in row]
            fields=[[values[a]['err'][i][t] for i in idx] for a in ('X','A0',name)]
            item=guard(src[idx],*fields)
            assert cfg['guard_support'][t]==[item['n'],item['sources']]
            if name in ('A0','M0'):
                assert abs(item['guard']-history['guards'][name][t])<=cfg['tolerances']['guard']
            group[t]=item
        guards[name]=group
        gates[name]=flags(name,scores,group)
        if name in ('A0','M0'):
            assert gates[name]==history['flags'][name]
        leave[name]=[flags(name,scores,group,B+1+i,str(i)) for i in range(n)]
    contrasts={a+'_minus_'+b:paired(scores[a],scores[b],n,g) for a in ARMS
               for b in ('A0','M0','direct26','linear26') if b!=a}
    matches={a:compare(a,roster[:-2],scores,n) for a in ARMS}
    simple={a:compare(a,['M0','r0.25','r0.5','r0.75','r1'],scores,n) for a in ARMS}
    main=compare('blend26',roster,scores,n)
    if matches['blend26']['estimate'] is not None:
        assert main['estimate']<=matches['blend26']['estimate']+1e-9
    ok=bool(gates['blend26']['passed'] and main['supported'] and main['conservative_lower']>0)
    outcome=dict(status='review_required',eligible=['blend26'] if ok else [],proposed='blend26' if ok else None)
    result=dict(version='r26',protocol=lock['protocol'],seed=42,draws=B,sources=n,clips=len(src),
                technical=dict(passed=True,weights=weights,old_point_error=errors,constructed=True,
                               network=lock['network'],render=lock['render'],manifest=lock['manifest']),
                systems=systems,guards=guards,gates=gates,leave_source_out=leave,
                matched={'blend26':{'simple':main}},historical_comparison=matches,m1_comparison=simple,paired_contrasts=contrasts,
                decision=outcome)
    save('result.json',result)
    save('proof.json',dict(protocol=lock['protocol'],revision=lock['revision'],role='summary',weights=weights,
         build=sha('lock26.json'),payload=sha(OUTPUT/'result.json'),gpu=False,numpy=np.__version__,
         scipy=scipy.__version__,elapsed=time.monotonic()-start))


if __name__=='__main__':
    with threadpool_limits(1):
        run()
