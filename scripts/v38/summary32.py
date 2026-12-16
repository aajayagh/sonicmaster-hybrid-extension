"""R32. Paired evaluation with the fixed-phase R29 output and two directional controls."""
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

ARMS=('mirror32','separate32','common32')
P=ARMS[-1]
BASE='b100k5'
INTERVAL='h100k5'
FIXED='free29'
FOCUS=('A0','M0',BASE,INTERVAL,FIXED,*ARMS)
B=10000


def tables(spec,lock):
    first,=ROOT.rglob('r25-index.json')
    second,=ROOT.rglob('r32-index.json')
    assert first.parent!=second.parent
    assert sha(first)==spec['inputs']['r25_manifest']==sha('plans.json')
    assert sha(second)==lock['manifest']==sha('exports32.json')
    for file,count in ((first,29),(second,8)):
        info=load(file)
        assert len(info['files'])==count
        assert all(sha(file.parent/name)==digest for name,digest in info['files'].items())
    meta=load(second)
    assert meta['protocol']==lock['protocol'] and meta['render']==lock['render']
    assert meta['history']==spec['inputs']['history']
    assert meta['prior']==lock['prior'] and meta['network']==lock['network']
    assert meta['fixed_exports']==lock['fixed_exports']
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
    extra=load(new/'scores32.bin')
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
    assert len(values)==66 and set(values).isdisjoint(masks)
    return old,new,data,original,extra,masks,load(new/'diagnostics32.bin')


def check_diagnostics(rows,w,n,g):
    assert set(rows)=={FIXED,*ARMS}
    # These contrasts do not determine eligibility. Every recording is retained.
    keys=('ipd','covariance','width','peak_change','residual')
    checked={}
    values={}
    for arm,group in rows.items():
        assert len(group)==560
        for row in group:
            assert type(row['zero_weight']) is bool and 0<=row['ipd']<=2.
            assert 0<=row['covariance']<=1+1e-5 and 0<=row['clipped']<=2*1320960
            assert max(row[k] for k in ('ordering','power','objective'))<=1e-6
            assert arm=='separate32' or row['cross']<=1e-6
            assert arm!='mirror32' or row['chord']<=1e-6
            assert not row['zero_weight'] or row['ipd']==0.
            assert all(np.isfinite(x) and x>=0 for x in row.values())
        assert [v['zero_weight'] for v in group]==[v['zero_weight'] for v in rows[FIXED]]
        values[arm]={k:(w @ np.array([v[k] for v in group],dtype=float))/w.sum(1) for k in keys}
        checked[arm]=dict(means={k:float(v[0]) for k,v in values[arm].items()},
            clipped=sum(v['clipped'] for v in group),weightless=sum(v['zero_weight'] for v in group),
            maxima={k:max(v[k] for v in group) for k in ('ordering','power','objective','cross','peak_change')})
    assert checked[FIXED]['maxima']['peak_change']==0.
    checked['mirror32']['maxima']['chord']=max(r['chord'] for r in rows['mirror32'])
    contrasts={}
    for other in (FIXED,*ARMS[:-1]):
        contrasts[other]={}
        for k in keys:
            delta=values[P][k]-values[other][k]
            item=interval(delta,n,g,False)
            assert item['valid_draws']==B
            omitted=delta[B+1:B+1+n]
            item.update(omit_min=float(omitted.min()),omit_max=float(omitted.max()),omissions=len(omitted))
            contrasts[other][k]=item
    return dict(arms=checked,common_minus=contrasts)


def run():
    start=time.monotonic()
    assert Path.cwd()==Path('/kaggle/temp/r32') and OUTPUT.is_dir()
    cfg=load('spec32.json')
    lock=load('lock32.json')
    assert lock['role']=='summary' and lock['protocol']==sha('spec32.json')
    assert cfg['run_id']=='r32' and cfg['renders']==list(ARMS) and cfg['alternatives']==[P]
    assert all(sha(name)==h for name,h in lock['files'].items()) and constructed()
    old,new,data,history,extra,masks,diagnostics=tables(cfg,lock)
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
    assert len(roster)==204 and set(scores)==set(roster)|{P} and len(scores)==205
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
    for name in (BASE,INTERVAL,FIXED,*ARMS):
        z=array(new/(name+'.bin'))
        assert z.shape==clean.shape==(560,512) and np.isfinite(z).all()
        fad=PooledFAD(clean,z)
        col=np.asarray([fad(row) for row in w])
        assert np.isfinite(col).all() and (col>=0).all()
        scores[name]['fad_clap']=col
    systems={a:{k:float(v[0]) for k,v in scores[a].items()} for a in scores}
    for a in ('A0','M0','X',BASE,INTERVAL,FIXED):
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
    analysis=check_diagnostics(diagnostics,w,n,g)
    ok=bool(gates[P]['passed'] and main['supported'] and main['conservative_lower']>0)
    outcome=dict(status='review_required',eligible=[P] if ok else [],proposed=P if ok else None)
    result=dict(version='r32',protocol=lock['protocol'],seed=42,draws=B,sources=n,clips=len(src),
                technical=dict(passed=True,weights=weights,old_point_error=errors,constructed=True,
                               fixed_exports=lock['fixed_exports'],network=lock['network'],prior=lock['prior'],render=lock['render'],manifest=lock['manifest']),
                systems=systems,guards=guards,gates=gates,leave_source_out=leave,
                matched={P:{'simple':main}},historical_comparison=historical,m1_comparison=simple,
                paired_contrasts=contrasts,diagnostics=analysis,decision=outcome,
                coverage={k:len(values[k]['pq']) for k in ARMS},
                reverb=dict(clips=len(rev),sources=nr,paired_vs_A0=subset))
    save('result.json',result)
    save('proof.json',dict(protocol=lock['protocol'],revision=lock['revision'],role='summary',weights=weights,
         build=sha('lock32.json'),payload=sha(OUTPUT/'result.json'),gpu=False,numpy=np.__version__,
         scipy=scipy.__version__,elapsed=time.monotonic()-start))


if __name__=='__main__':
    with threadpool_limits(1):
        run()
