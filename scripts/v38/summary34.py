"""R34 private recording-level reduction. Read each frozen arm exactly once."""
import json
from pathlib import Path
import hashlib
import time

import numpy as np
import scipy
from threadpoolctl import threadpool_limits
from scripts.v36.summarize_scores import GUARDS, REVERB
from scripts.v37.paired import guard
from scripts.v37.frozen_stats import interval, draw_weights, PooledFAD
from .summary32 import tables as prior_tables
from .r25_worker import pooled, array, paired, constructed
from .summary import flags, MAIN
from .summary26 import compare
from .worker import ROOT, OUTPUT, sha, load, save

ARMS=('energy34','direct34','lapped34')
P=ARMS[-1]
BASE='b100k5'
INTERVAL='h100k5'
FIXED='free29'
FOCUS=('A0','M0',BASE,INTERVAL,FIXED,*ARMS)
B=10000


def fingerprint(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def inputs(spec,lock):
    old,new,data,history,extra,masks,_=prior_tables(spec,lock['r32'])
    frozen=load('history34.json')
    assert set(frozen['points'])==set(spec['control_names'][:-2])
    assert all(abs(row[key]-frozen['points'][arm][key])<=spec['tolerances'][key]
               for arm,row in extra['points'].items() for key in ('pq','ssim'))
    extra['points']=frozen['points']
    extra['guards']=frozen['guards']
    dirs={}
    for evidence in ROOT.rglob('proof.json'):
        # The two numerical datasets carry no proof.json. Every mounted worker must be known.
        proof=load(evidence)
        role=proof['role']
        assert role in spec['groups'] and role not in dirs
        assert sha(evidence)==lock['render'][role] and proof['protocol']==lock['protocol']
        assert proof['revision']==lock['revision'] and proof['arms']==spec['groups'][role]
        dirs[role]=evidence.parent
    assert set(dirs)==set(spec['groups'])
    diagnostics={}
    embeddings={}
    for role,arms in spec['groups'].items():
        arm,=arms
        root=dirs[role]
        proof=load(root/'proof.json')
        base=root/'wave34'
        assert sha(root/'exports.json')==proof['exports']
        assert all(sha((root if name=='diagnostics.json' else base)/name)==h
                   for name,h in proof['payload'].items())
        files=load(root/'exports.json')
        pq=load(base/'pq.json')
        spectral=load(base/'spectral.json')
        rows=load(root/'diagnostics.json')
        ids=pq['ids']
        assert len(ids)==560 and sorted(files)==sorted(rows)==sorted(spectral)==ids
        assert fingerprint(ids)==spec['inputs']['order']
        assert fingerprint({i:files[i][FIXED] for i in ids})==spec['inputs']['fixed_exports']
        assert all(set(rows[i])==set(files[i])=={arm,FIXED} and set(spectral[i])=={arm} for i in ids)
        assert set(pq['scores'])=={arm} and arm not in data['values']
        data['values'][arm]=dict(pq=pq['scores'][arm],ssim=[spectral[i][arm]['ssim'] for i in ids],
            kl1000=[spectral[i][arm]['kl1000'] for i in ids],err=[spectral[i][arm]['guard_errors'] for i in ids])
        with np.load(base/'embeddings.npz',allow_pickle=False) as z:
            assert list(z['ids'])==ids
            embeddings[arm]=z[arm]
        diagnostics[arm]=[rows[i][arm] for i in ids]
        baseline=[rows[i][FIXED] for i in ids]
        first=diagnostics.setdefault(FIXED,baseline)
        for a,b in zip(first,baseline,strict=True):
            assert set(a)==set(b)
            for key,value in a.items():
                if key in ('zero_base','zero_truth','clipped'):
                    assert value==b[key]
                else:
                    assert abs(value-b[key])<=1e-6
    assert len(data['values'])==69 and set(embeddings)==set(ARMS)
    return old,new,data,history,extra,masks,diagnostics,embeddings


def check_diagnostics(rows,w,n,g):
    assert set(rows)=={FIXED,*ARMS}
    keys=('clean','base','width','peak_change')
    checked={}
    values={}
    for arm,group in rows.items():
        assert len(group)==560
        for i,row in enumerate(group):
            assert all(np.isfinite(x) and x>=0 for x in row.values())
            assert 0<=row['clipped']<=2*1320960
            for flag,field in [('zero_truth','clean'),('zero_base','base')]:
                assert type(row[flag]) is bool and (not row[flag] or row[field]==0)
                assert row[flag]==rows[FIXED][i][flag]
            if arm!=FIXED:
                assert row['blocks']==2580 and max(row['block_energy'],row['objective'])<=1e-6
                assert arm==ARMS[0] or max(row['block_gram'],row['global_gram'])<=1e-6
        values[arm]={k:(w @ np.array([v[k] for v in group],dtype=float))/w.sum(1) for k in keys}
        checked[arm]=dict(means={k:float(v[0]) for k,v in values[arm].items()},
            clipped=sum(v['clipped'] for v in group),zero_truth=sum(v['zero_truth'] for v in group),
            zero_base=sum(v['zero_base'] for v in group))
        if arm!=FIXED:
            checked[arm].update(counts={k:sum(r[k] for r in group) for k in ('rank_one','blocks','fallback')},
                maxima={k:max(r[k] for r in group) for k in ('block_energy','block_gram','global_gram','objective')})
    assert checked[FIXED]['means']['peak_change']==0.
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
    return dict(arms=checked,lapped_minus=contrasts)


def run():
    start=time.monotonic()
    assert Path.cwd()==Path('/kaggle/temp/r34') and OUTPUT.is_dir()
    cfg=load('spec34.json')
    lock=load('lock34.json')
    assert lock['role']=='summary' and lock['protocol']==sha('spec34.json')
    assert cfg['run_id']=='r34' and cfg['renders']==list(ARMS) and cfg['alternatives']==[P]
    assert all(sha(name)==h for name,h in lock['files'].items()) and constructed()
    old,new,data,history,extra,masks,diagnostics,embeddings=inputs(cfg,lock)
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
    assert len(roster)==207 and set(scores)==set(roster)|{P} and len(scores)==208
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
        z=embeddings[name] if name in embeddings else array(new/(name+'.bin'))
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
    result=dict(version='r34',protocol=lock['protocol'],seed=42,draws=B,sources=n,clips=len(src),
                technical=dict(passed=True,weights=weights,old_point_error=errors,constructed=True,
                               fixed_exports=cfg['inputs']['fixed_exports'],network=cfg['inputs']['fitboth'],
                               prior=lock['prior'],render=lock['render'],manifest=lock['r32']['manifest']),
                systems=systems,guards=guards,gates=gates,leave_source_out=leave,
                matched={P:{'simple':main}},historical_comparison=historical,m1_comparison=simple,
                paired_contrasts=contrasts,diagnostics=analysis,decision=outcome,
                coverage={k:len(values[k]['pq']) for k in ARMS},
                reverb=dict(clips=len(rev),sources=nr,paired_vs_A0=subset))
    save('result.json',result)
    save('proof.json',dict(protocol=lock['protocol'],revision=lock['revision'],role='summary',weights=weights,
         build=sha('lock34.json'),payload=sha(OUTPUT/'result.json'),gpu=False,numpy=np.__version__,
         scipy=scipy.__version__,elapsed=time.monotonic()-start))


if __name__=='__main__':
    with threadpool_limits(1):
        run()
