"""Kaggle-only R28. Bind complete decisions from the frozen cue before reading any evaluator fields."""
from pathlib import Path
import hashlib
import time

import numpy as np
import scipy
from threadpoolctl import threadpool_limits
from scripts.v36.summarize_scores import GUARDS
from scripts.v37.paired import guard, draw_weights, PooledFAD
from . import method28 as router
from .projection27 import project, independent, constructed as geometry
from .r25_worker import array, routes, paired, constructed
from .summary26 import compare
from .summary import flags
from .worker import ROOT, OUTPUT, sha, load, save

M,H=router.MEDIAN,router.INTERVAL
A,Z=router.CANDIDATE,router.REVERSE
FIXED=(M,H)
POLICIES=(A,Z)
ANCHORS=('X','A0','M0')
B=10000
METRICS=('pq','ssim','kl1000')


def tables(spec):
    first,=ROOT.rglob('r25-index.json')
    second,=ROOT.rglob('r28-index.json')
    assert first.parent!=second.parent
    assert sha(first)==spec['clean_manifest']==sha('plans.json')
    assert sha(second)==spec['extra_manifest']
    for file,count in [(first,29),(second,27)]:
        info=load(file)
        assert len(info['files'])==count
        assert all(sha(file.parent/name)==digest for name,digest in info['files'].items())
    anchor,extra=first.parent,second.parent
    manifest=load(second)
    assert manifest['order']==load(first)['provenance']['source_order']
    assert manifest['weights']==spec['weights'] and manifest['protocol16']==spec['parent']['r16']['protocol']
    assert manifest['parents']==spec['exports']
    cue=load(anchor/'decisions25.bin')
    decisions=router.choose(cue['modulation'])
    assert tuple(decisions)==POLICIES
    assert all(v.shape==(560,) and v.dtype==np.bool_ for v in decisions.values())
    assert (decisions[A]!=decisions[Z]).all()
    for v in decisions.values():
        v.flags.writeable=False
    frozen={k:hashlib.sha256(v.astype('u1').tobytes()).hexdigest() for k,v in decisions.items()}
    masks=routes(cue)
    assert not set(masks).intersection((*POLICIES,*FIXED))
    # Outcome access starts below. No label or per-clip measurement enters choose().
    data=load(anchor/'scores25.bin')
    old=load(anchor/'history25.bin')
    fixed=load(extra/'rows28.bin')
    assert set(fixed)==set(FIXED)
    value=data['values']
    assert set(value)==set(spec['direct']) and set(masks)==set(spec['routed'])
    for role in FIXED:
        assert set(value[role])=={'pq','ssim'} and set(fixed[role])=={'kl1000','err'}
        value[role].update(fixed[role])
        assert len(value[role]['err'])==560
    for role,use in decisions.items():
        assert role not in value
        value[role]={v:np.where(use,value[M][v],value[H][v]) for v in METRICS}
        value[role]['err']=[value[M if yes else H]['err'][i] for i,yes in enumerate(use)]
    return anchor,extra,data,masks,old,decisions,frozen


def fad(scores,anchor,extra,w,decisions):
    # Each stored endpoint draw is itself a distance between pooled embeddings.
    for store,arms in [(anchor,('A0','M0')),(extra,FIXED)]:
        for role in arms:
            x=np.full(len(w),np.nan)
            for i in range(8):
                idx=array(store/f'part{i}-indices.bin')
                want=([0] if i==0 else [])+list(range(1250*i+1,1250*(i+1)+1))
                if i==7:
                    want+=list(range(B+1,len(w)))
                assert idx.dtype.kind in 'iu' and idx.tolist()==want
                col=array(store/f'part{i}-{role}.bin')
                assert col.shape==idx.shape and np.isnan(x[idx]).all()
                x[idx]=col
            assert np.isfinite(x).all() and (x>=0).all()
            scores[role]['fad_clap']=x
    clean=array(anchor/'clean25.bin')
    first,second=[array(extra/(k+'.bin')) for k in FIXED]
    assert first.shape==second.shape==clean.shape==(560,512) and np.isfinite([first,second,clean]).all()
    for role,mask in decisions.items():
        # Select the stored embedding of the entire delivered clip. Never average distances.
        chosen=np.where(mask[:,None],first,second)
        assert np.array_equal(chosen[mask],first[mask]) and np.array_equal(chosen[~mask],second[~mask])
        pooled=PooledFAD(clean,chosen)
        values=np.asarray([pooled(row) for row in w])
        assert values.shape==(len(w),) and np.isfinite(values).all() and (values>=0).all()
        scores[role]['fad_clap']=values


def perturbation(scores,records,controls,point):
    # Secondary only. Calibrate on the fixed comparisons of this one candidate.
    maximum=np.zeros(B)
    centers=[]
    scales=[]
    floor_count=0
    for k in controls:
        delta=np.stack([scores[k][q][:B+1]-scores[A][q][:B+1] for q in ('pq','ssim')],axis=1)
        source=records[k]-records[A]
        se=source.std(axis=0,ddof=1)/np.sqrt(len(source))
        assert np.allclose(source.mean(axis=0),delta[0],atol=1e-12,rtol=0.)
        floor_count+=int((se<1e-9).sum())
        scale=np.maximum(se,1e-9)
        values=np.abs(delta[1:]-delta[0])/scale
        np.maximum(maximum,values.max(axis=1),out=maximum)
        centers.append(delta[0])
        scales.append(scale)
    critical=float(np.quantile(maximum,.95,method='higher'))
    assert np.isfinite(maximum).all() and critical>0 and np.count_nonzero(maximum<=critical)>=9500
    center=np.stack(centers)
    radius=critical*np.stack(scales)
    band=project(center,radius)
    error=independent(center,radius,band)
    if point is not None:
        assert band['possible'] and band['lower']<=point+1e-9
    if band['guaranteed']:
        assert point is not None and band['upper']>=point-1e-9
    return dict(region=band,critical=critical,lp_error=error,floored=floor_count,
                coordinates=int(center.size),positive=band['guaranteed'] and band['lower']>0.)


def run():
    started=time.monotonic()
    assert Path.cwd()==Path('/kaggle/temp/r28') and OUTPUT.is_dir()
    cfg,lock=load('screen.json'),load('binding.json')
    assert cfg['id']==cfg['run_id']=='r28' and sha('screen.json')==lock['protocol']
    assert all(sha(k)==v for k,v in lock['files'].items())
    assert cfg['payload']=={k:v for k,v in lock['files'].items() if k!='screen.json'}
    assert cfg['stats']['seed']==42 and cfg['stats']['draws']==B and cfg['alternatives']==[A]
    assert cfg['arms']==list(POLICIES) and cfg['fixed']==list(FIXED)
    assert router.constructed() and constructed() and geometry()==18
    anchor,extra,data,masks,old,decisions,frozen=tables(cfg)
    src=np.asarray(data['sources'])
    assert np.array_equal(src,np.repeat(np.arange(80),7))
    w,n,g=draw_weights(src)
    weights=hashlib.sha256(w.astype('<i4').tobytes()).hexdigest()
    assert weights==cfg['weights'] and w.shape==(10101,560) and (n,g)==(80,20)
    values=data['values']
    den=w.sum(axis=1)
    scores={}
    records={}
    for name in [*values,*masks]:
        if name in masks:
            use,target=masks[name]
            assert target not in POLICIES
            cols={k:np.where(use,values[target][k],values['A0'][k]) for k in ('pq','ssim')}
        else:
            cols={k:v for k,v in values[name].items() if k in METRICS}
        assert all(len(a)==560 and np.isfinite(a).all() for a in cols.values())
        scores[name]={k:w@np.asarray(a,dtype=float)/den for k,a in cols.items()}
        records[name]=np.stack([np.asarray(cols[k],dtype=float).reshape(n,7).mean(1) for k in ('pq','ssim')],1)
    roster=cfg['control_names']
    assert len(roster)==len(set(roster))==181 and set(scores)==set(roster)|{A}
    assert roster[-2:]==['X',Z] and set(roster[:-2])==set(old['points'])
    errors={k:max(abs(float(scores[a][k][0])-v[k]) for a,v in old['points'].items()) for k in ('pq','ssim')}
    assert all(v<=cfg['tolerances'][k] for k,v in errors.items())
    # Complementary decisions conserve the pair's sum for every additive score and every draw.
    residual={k:float(np.max(np.abs(scores[A][k]+scores[Z][k]-scores[M][k]-scores[H][k]))) for k in METRICS}
    assert max(residual.values())<=1e-9
    fad(scores,anchor,extra,w,decisions)
    focus=ANCHORS+FIXED+POLICIES
    systems={a:{k:float(v[0]) for k,v in scores[a].items()} for a in focus}
    for a in ANCHORS:
        for k,metric in systems[a].items():
            assert abs(metric-old['metrics'][a][k])<=cfg['tolerances'][k]
    tags=data['tags']
    assert len(tags)==560 and list(GUARDS)==cfg['guard_order']
    guards,gates,leave={},{},{}
    for name in focus:
        table={}
        for t in GUARDS:
            idx=[i for i,row in enumerate(tags) if t in row]
            columns=[[values[k]['err'][i][t] for i in idx] for k in ('X','A0',name)]
            item=guard(src[idx],*columns)
            assert cfg['guard_support'][t]==[item['n'],item['sources']]
            if name in ('A0','M0'):
                assert abs(item['guard']-old['guards'][name][t])<=cfg['tolerances']['guard']
            table[t]=item
        guards[name]=table
        gates[name]=flags(name,scores,table)
        if name in ('A0','M0'):
            assert gates[name]==old['flags'][name]
        leave[name]=[flags(name,scores,table,B+1+i,str(i)) for i in range(n)]
    residual['guard']=max(abs(guards[A][t]['guard']+guards[Z][t]['guard']-
                              guards[M][t]['guard']-guards[H][t]['guard']) for t in GUARDS)
    assert residual['guard']<=1e-9
    contrasts={a+'_minus_'+b:paired(scores[a],scores[b],n,g) for a in POLICIES
               for b in ('A0','M0',M,H,Z) if b!=a}
    historical={a:compare(a,roster[:-1],scores,n) for a in POLICIES}
    fixed={a:compare(a,list(FIXED),scores,n) for a in POLICIES}
    m1={a:compare(a,['M0','r0.25','r0.5','r0.75','r1'],scores,n) for a in POLICIES}
    main=compare(A,roster,scores,n)
    if historical[A]['estimate'] is not None:
        assert main['estimate']<=historical[A]['estimate']+1e-9
    ok=bool(gates[A]['passed'] and main['supported'] and main['conservative_lower']>0)
    decision=dict(status='review_required',eligible=[A] if ok else [],proposed=A if ok else None)
    diagnostic=perturbation(scores,records,roster,main['estimate'])
    routing={}
    for name,v in decisions.items():
        assert hashlib.sha256(v.astype('u1').tobytes()).hexdigest()==frozen[name]
        routing[name]=dict(mask=frozen[name],median_clips=int(v.sum()),interval_clips=int((~v).sum()),
                           split_recordings=int(np.sum(np.ptp(v.astype(int).reshape(n,7),axis=1)>0)))
    result=dict(version='r28',protocol=lock['protocol'],stage=cfg['stage'],passed=True,seed=42,draws=B,
                sources=n,clips=len(src),new_variants=2,parent=cfg['parent'],weights=weights,routing=routing,
                technical=dict(passed=True,constructed=True,weights=weights,manifest=cfg['extra_manifest'],
                               old_point_error=errors,conservation=residual),
                systems=systems,guards=guards,gates=gates,leave_source_out=leave,
                matched={A:{'simple':main}},historical_comparison=historical,fixed_comparison=fixed,
                m1_comparison=m1,paired_contrasts=contrasts,projection=diagnostic,decision=decision)
    assert 0<time.monotonic()-started<=3600*cfg['compute']['cpu_hours_max']
    save('result.json',result)
    save('proof.json',dict(protocol=lock['protocol'],revision=lock['revision'],role=result['stage'],
         build=sha('binding.json'),meta=cfg['clean_manifest'],extra=cfg['extra_manifest'],gpu=False,
         numpy=np.__version__,scipy=scipy.__version__,weights=weights,payload=sha(OUTPUT/'result.json'),
         elapsed=time.monotonic()-started))


if __name__=='__main__':
    with threadpool_limits(1):
        run()
