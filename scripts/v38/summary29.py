"""R29. Matched comparisons with a fixed development roster and separate stereo checks."""
from pathlib import Path
import hashlib
import time

import numpy as np
import scipy
from threadpoolctl import threadpool_limits
from scripts.v36.summarize_scores import GUARDS, REVERB
from scripts.v37.paired import guard
from scripts.v37.frozen_stats import interval, draw_weights, PooledFAD
from .method28 import choose
from .r25_worker import routes, pooled, array, paired, constructed
from .summary import flags, MAIN
from .summary26 import compare
from .worker import ROOT, OUTPUT, sha, load, save

ARMS=('free29','flat29','project29')
P=ARMS[-1]
BASE='b100k5'
INTERVAL='h100k5'
FOCUS=('A0','M0',BASE,INTERVAL,*ARMS)
B=10000


def tables(spec,lock):
    first,=ROOT.rglob('r25-index.json')
    second,=ROOT.rglob('r29-index.json')
    assert first.parent!=second.parent
    assert sha(first)==spec['inputs']['r25_manifest']==sha('plans.json')
    assert sha(second)==lock['manifest']==sha('exports29.json')
    for file,count in ((first,29),(second,7)):
        info=load(file)
        assert len(info['files'])==count
        assert all(sha(file.parent/name)==digest for name,digest in info['files'].items())
    meta=load(second)
    assert meta['protocol']==lock['protocol'] and meta['render']==lock['render']
    assert meta['history']==spec['inputs']['history']
    old,new=first.parent,second.parent
    cue=load(old/'decisions25.bin')
    fixed=choose(cue['modulation'])
    assert list(fixed)==['rise28','reverse28'] and (fixed['rise28']!=fixed['reverse28']).all()
    for use in fixed.values():
        assert use.shape==(560,) and use.dtype==np.bool_
        use.flags.writeable=False
    masks=routes(cue)
    assert len(masks)==139 and not set(fixed)&set(masks)
    data=load(old/'scores25.bin')
    original=load(old/'history25.bin')
    extra=load(new/'scores29.bin')
    assert extra['order']==load(first)['provenance']['source_order']
    values=data['values']
    for k,v in extra['parents'].items():
        assert k in (BASE,INTERVAL) and set(v)=={'kl1000','err'}
        assert set(values[k])=={'pq','ssim'}
        values[k].update(v)
    assert set(extra['parents'])=={BASE,INTERVAL}
    assert set(extra['values']).isdisjoint(set(values)|set(fixed)|set(masks))
    values.update(extra['values'])
    for role,use in fixed.items():
        values[role]={k:np.where(use,values['n100k5'][k],values[INTERVAL][k]) for k in ('pq','ssim')}
    assert len(values)==54 and set(values).isdisjoint(masks)
    return old,new,data,original,extra,masks,load(new/'spatial29.bin')


def observation_intervals(rows,weights,n,g):
    out={}
    for role in (BASE,*ARMS):
        row=rows[role]
        keys=['covariance','width'] if role==BASE else ['covariance','width','drift']
        for k in keys:
            x=np.asarray(row[k],float)
            assert x.shape==(560,) and np.isfinite(x).all() and x.min()>=0.
            if k!='width':
                assert x.max()<=1.00001
            out[role,k]=weights@x/weights.sum(1)
    def estimate(x):
        info=interval(x,n,g,False)
        assert info['valid_draws']==B
        omit=x[B+1:B+1+n]
        return dict(**info,omit_min=float(omit.min()),omit_max=float(omit.max()),omissions=len(omit))
    contrasts={}
    for ref in (BASE,*ARMS[:-1]):
        keys=('covariance','width') if ref==BASE else ('covariance','width','drift')
        contrasts[ref]={k:estimate(out[P,k]-out[ref,k]) for k in keys}
    desc={}
    for role in ARMS:
        row=rows[role]
        clips=np.asarray(row['clipped'])
        assert clips.shape==(560,) and clips.dtype.kind in 'ui' and (clips>=0).all()
        assert all(len(row[k])==560 and np.isfinite(row[k]).all() for k in ('power','before','peak_db'))
        assert max(row['power'])<=1e-6 and max(row['peak_db'])<=4.000001
        if role!='free29':
            assert max(row['before'])<=1e-6
        desc[role]=dict(clipped_samples=int(clips.sum()),affected=int((clips>0).sum()),
                        max_power=max(row['power']),max_before=max(row['before']),peak_db=max(row['peak_db']),
                        distance=float(out[role,'drift'][0]))
    a=np.asarray(rows[P]['retained'],float)
    assert a.shape==(560,24) and np.isfinite(a).all() and a.min()>=0 and a.max()<=1
    return dict(contrasts=contrasts,diagnostics=desc,contracted=int((a<1.).sum()),bands=int(a.size),
                retention=np.quantile(a,[0.,.25,.5,.75,1.]).tolist())


def run():
    start=time.monotonic()
    assert Path.cwd()==Path('/kaggle/temp/r29') and OUTPUT.is_dir()
    cfg=load('spec29.json')
    lock=load('lock29.json')
    assert lock['role']=='summary' and lock['protocol']==sha('spec29.json')
    assert cfg['run_id']=='r29' and cfg['renders']==list(ARMS) and cfg['alternatives']==[P]
    assert all(sha(name)==h for name,h in lock['files'].items()) and constructed()
    assert lock['network']==cfg['inputs']['fitboth']
    old,new,data,history,extra,masks,spatial=tables(cfg,lock)
    src=np.asarray(data['sources'])
    assert np.array_equal(src,np.repeat(np.arange(80),7))
    w,n,g=draw_weights(src)
    weights=hashlib.sha256(w.astype('<i4').tobytes()).hexdigest()
    assert weights==cfg['weights'] and w.shape==(10101,560) and (n,g)==(80,20)
    values=data['values']
    scores={}
    den=w.sum(axis=1)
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
    assert len(roster)==192 and set(scores)==set(roster)|{P} and len(scores)==193
    assert roster[-2:]==list(ARMS[:2]) and set(roster[:-2])==set(extra['points'])
    assert len(history['points'])==179 and set(history['points'])<=set(extra['points'])
    for arm,v in history['points'].items():
        assert all(abs(extra['points'][arm][k]-v[k])<=cfg['tolerances'][k] for k in ('pq','ssim'))
    errors={k:max(abs(float(scores[a][k][0])-v[k]) for a,v in extra['points'].items())
            for k in ('pq','ssim')}
    assert all(v<=cfg['tolerances'][k] for k,v in errors.items())
    for name,v in pooled(old,w).items():
        scores[name]['fad_clap']=v
    clean=array(old/'clean25.bin')
    for name in (BASE,INTERVAL,*ARMS):
        z=array(new/(name+'.bin'))
        assert z.shape==clean.shape==(560,512) and np.isfinite(z).all()
        fad=PooledFAD(clean,z)
        col=np.asarray([fad(row) for row in w])
        assert np.isfinite(col).all() and (col>=0).all()
        scores[name]['fad_clap']=col
    systems={a:{k:float(v[0]) for k,v in scores[a].items()} for a in scores}
    for a in ('A0','M0','X',BASE,INTERVAL):
        for k in ('pq','ssim','kl1000','fad_clap'):
            assert abs(systems[a][k]-extra['points'][a][k])<=cfg['tolerances'][k]
    tags=data['tags']
    assert len(tags)==560 and list(GUARDS)==cfg['guard_order']
    # Subgroup membership is used only after all policies and exports have been fixed.
    rev=[i for i,row in enumerate(tags) if set(row)&REVERB]
    wr,nr,gr=draw_weights(src[rev])
    assert (len(rev),nr)==(214,79)
    subset={}
    for arm in FOCUS[1:]:
        subset[arm]={}
        for k in ('pq','ssim'):
            delta=np.asarray(values[arm][k])[rev]-np.asarray(values['A0'][k])[rev]
            subset[arm][k]=interval(wr@delta/wr.sum(1),nr,gr,False)
    guards,gates,leave={},{},{}
    for name in FOCUS:
        group={}
        for t in GUARDS:
            idx=[i for i,row in enumerate(tags) if t in row]
            fields=[[values[a]['err'][i][t] for i in idx] for a in ('X','A0',name)]
            item=guard(src[idx],*fields)
            assert cfg['guard_support'][t]==[item['n'],item['sources']]
            if name in extra['guards']:
                assert abs(item['guard']-extra['guards'][name][t])<=cfg['tolerances']['guard']
            group[t]=item
        guards[name]=group
        gates[name]=flags(name,scores,group)
        leave[name]={str(i):flags(name,scores,group,B+1+i,str(i)) for i in range(n)}
    contrasts={a+'_minus_'+b:paired(scores[a],scores[b],n,g) for a in ARMS
               for b in FOCUS[:-1] if b!=a}
    historical={a:compare(a,roster[:-2],scores,n) for a in ARMS}
    simple={a:compare(a,MAIN,scores,n) for a in ARMS}
    main=compare(P,roster,scores,n)
    if historical[P]['estimate'] is not None:
        assert main['estimate']<=historical[P]['estimate']+1e-9
    analysis=observation_intervals(spatial,w,n,g)
    ok=bool(gates[P]['passed'] and main['supported'] and main['conservative_lower']>0)
    outcome=dict(status='review_required',eligible=[P] if ok else [],proposed=P if ok else None)
    result=dict(version='r29',protocol=lock['protocol'],seed=42,draws=B,sources=n,clips=len(src),
                technical=dict(passed=True,weights=weights,old_point_error=errors,constructed=True,
                               network=lock['network'],render=lock['render'],manifest=lock['manifest']),
                systems=systems,guards=guards,gates=gates,leave_source_out=leave,
                matched={P:{'simple':main}},historical_comparison=historical,m1_comparison=simple,
                paired_contrasts=contrasts,spatial=analysis,decision=outcome,
                coverage={k:len(values[k]['pq']) for k in ARMS},
                reverb=dict(clips=len(rev),sources=nr,paired_vs_A0=subset))
    save('result.json',result)
    save('proof.json',dict(protocol=lock['protocol'],revision=lock['revision'],role='summary',weights=weights,
         build=sha('lock29.json'),payload=sha(OUTPUT/'result.json'),gpu=False,numpy=np.__version__,
         scipy=scipy.__version__,elapsed=time.monotonic()-start))


if __name__=='__main__':
    with threadpool_limits(1):
        run()
