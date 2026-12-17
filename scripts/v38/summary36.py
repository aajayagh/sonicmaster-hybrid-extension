"""R36 private recording-level reduction. Read each frozen arm exactly once."""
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
from .r25_worker import pooled, array, paired, constructed, hull_point, PAIR
from .summary import flags, MAIN
from .summary26 import compare
from .worker import ROOT, OUTPUT, sha, load, save

ARMS=('uniform36','agree36')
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
    frozen=load('history36.json')
    assert set(frozen['points'])==set(spec['control_names'][:-1])
    assert all(abs(row[key]-frozen['points'][arm][key])<=spec['tolerances'][key]
               for arm,row in extra['points'].items() for key in ('pq','ssim'))
    extra['points']=frozen['points']
    extra['guards']=frozen['guards']
    dirs={}
    for evidence in ROOT.rglob('proof.json'):
        # The two numerical datasets carry no proof.json. Every mounted worker must be known.
        proof=load(evidence)
        role=proof['role']
        assert role not in dirs
        if role in spec['groups']:
            assert sha(evidence)==lock['render'][role] and proof['protocol']==lock['protocol']
            assert proof['revision']==lock['revision'] and proof['arms']==spec['groups'][role]
        else:
            tag=next(t for t in ('r34','r35') if proof['protocol']==spec['parent'][t]['protocol'])
            assert role in lock[tag] and sha(evidence)==lock[tag][role]
        dirs[role]=evidence.parent
    assert set(dirs)==set(spec['groups'])|set(lock['r34'])|set(lock['r35']) and len(dirs)==8
    assert lock['r34']==spec['inputs']['previous']
    for tag,roles in [('r34',('energy','direct','lapped')),('r35',('mean','linear','share'))]:
        assert set(roles)==set(lock[tag])
        for role in roles:
            root=dirs[role]
            proof=load(root/'proof.json')
            arm=role+tag[1:]
            base=root/('wave'+tag[1:])
            assert proof['arms']==[arm] and proof['protocol']==spec['parent'][tag]['protocol']
            assert all(sha(base/name)==proof['payload'][name] for name in ('spectral.json','pq.json'))
            old_pq=load(base/'pq.json')
            old_spec=load(base/'spectral.json')
            ids=old_pq['ids']
            assert sorted(old_spec)==ids and fingerprint(ids)==spec['inputs']['order']
            assert arm not in data['values'] and set(old_pq['scores'])=={arm}
            data['values'][arm]=dict(pq=old_pq['scores'][arm],ssim=[old_spec[i][arm]['ssim'] for i in ids])
    diagnostics={}
    embeddings={}
    for role,arms in spec['groups'].items():
        arm,=arms
        root=dirs[role]
        proof=load(root/'proof.json')
        base=root/'wave36'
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
                if key=='clipped':
                    assert value==b[key]
                else:
                    assert abs(value-b[key])<=1e-6
    assert len(data['values'])==74 and set(embeddings)==set(ARMS)
    return old,new,data,history,extra,masks,diagnostics,embeddings


def check_diagnostics(rows,w,n,g):
    assert set(rows)=={FIXED,*ARMS}
    keys=('nrmse','width','peak_change')
    same=('uniform','mean_gate','variation','displacement','full_displacement')
    checked={}
    values={}
    for arm,group in rows.items():
        assert len(group)==560
        for row in group:
            assert all(np.isfinite(x) and x>=0 for x in row.values())
            assert row['clipped']<=2*1320960
            if arm!=FIXED:
                assert row['silent']<=row['zero']<=row['knots']==2581
                assert row['uniform']<=1 and row['mean_gate']<=1 and row['variation']<=.50000001
                scale=row['base_energy']
                bound=1.e-10*scale
                assert row['budget_error']<=1.e-10 and row['target_energy']<=scale+bound
                assert abs(row['actual_energy']-row['target_energy'])<=bound
                assert abs(row['uniform']**2*scale-row['target_energy'])<=bound
                assert abs(row['displacement']**2*(2*1320960)-row['target_energy'])<=bound
        values[arm]={k:(w @ np.array([v[k] for v in group],dtype=float))/w.sum(1) for k in keys}
        checked[arm]=dict(means={k:float(v[0]) for k,v in values[arm].items()},
            clipped=sum(v['clipped'] for v in group))
        if arm!=FIXED:
            checked[arm].update(counts={k:sum(r[k] for r in group) for k in ('zero','silent','knots')},
                controller={k:float(np.mean([r[k] for r in group])) for k in same},
                worst_budget=max(r['budget_error'] for r in group))
    discrepancies=[]
    for a,b in zip(rows[ARMS[0]],rows[P],strict=True):
        for key in ('zero','silent','knots'):
            assert a[key]==b[key]
        for key in same:
            assert abs(a[key]-b[key])<=1.e-10
        scale=max(a['base_energy'],b['base_energy'])
        for key in ('base_energy','target_energy','actual_energy'):
            assert abs(a[key]-b[key])<=1.e-10*scale
        discrepancies.append(abs(a['actual_energy']-b['actual_energy'])/scale if scale else 0.)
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
    return dict(arms=checked,agree_minus=contrasts,energy_pairs=len(discrepancies),
                maximum_energy_error=max(discrepancies))


def support_audit(scores,roster,historical,full):
    """Independent hull reconstruction. This check cannot change the decision rule."""
    old=roster[:-1]
    assert len(old)==211 and len(roster)==212
    gaps=[[],[]]
    for i in range(B+1+80):
        cols={name:{field:scores[name][field][i:i+1] for field in PAIR} for name in roster}
        for series,group in zip(gaps,(old,roster),strict=True):
            top=hull_point(cols,group,scores[P]['pq'][i])
            series.append(np.nan if top is None else scores[P]['ssim'][i]-top)
    for values,report in zip(gaps,(historical,full),strict=True):
        assert (report['estimate'] is None)==(not np.isfinite(values[0]))
        if report['estimate'] is not None:
            assert abs(report['estimate']-values[0])<=1.e-9
        leave=report['leave_source_out']
        assert set(leave)=={str(i) for i in range(80)}
        for j,value in enumerate(values[B+1:]):
            actual=leave[str(j)]
            assert (actual is None)==(not np.isfinite(value))
            if actual is not None:
                assert abs(actual-value)<=1.e-9
        sample=np.asarray(values[1:B+1])
        valid=np.isfinite(sample)
        assert int(valid.sum())==report['valid_draws']
        assert abs(np.quantile(np.where(valid,sample,-2.),.025)-report['conservative_lower'])<=1.e-9
        if valid.any():
            assert np.allclose(np.quantile(sample[valid],[.025,.975]),report['conditional_ci95'],
                               atol=1.e-9,rtol=0)
    a,b=np.asarray(gaps)[:,1:B+1]
    seen,more=np.isfinite(a),np.isfinite(b)
    assert not (seen & ~more).any()
    penalty=a[seen]-b[seen]
    assert np.all(penalty>=-1.e-9)
    return dict(both=int(seen.sum()),added=int((more & ~seen).sum()),neither=int((~more).sum()),
                higher=int((penalty>1.e-9).sum()),
                reversed=int((seen & (a>1.e-9) & (b< -1.e-9)).sum()),
                boundary=int((seen & ((abs(a)<=1.e-9) | (abs(b)<=1.e-9))).sum()))


def run():
    start=time.monotonic()
    if not __debug__ or Path.cwd()!=Path('/kaggle/temp/r36') or not OUTPUT.is_dir():
        raise RuntimeError('Private Kaggle reduction with assertions required')
    cfg=load('spec36.json')
    lock=load('lock36.json')
    assert lock['role']=='summary' and lock['protocol']==sha('spec36.json')
    assert cfg['run_id']=='r36' and cfg['renders']==list(ARMS) and cfg['alternatives']==[P]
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
    assert len(roster)==212 and set(scores)==set(roster)|{P} and len(scores)==213
    assert roster[-1:]==list(ARMS[:1]) and set(roster[:-1])==set(extra['points'])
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
    historical={a:compare(a,roster[:-1],scores,n) for a in ARMS}
    simple={a:compare(a,MAIN,scores,n) for a in ARMS}
    main=compare(P,roster,scores,n)
    if historical[P]['estimate'] is not None:
        assert main['estimate']<=historical[P]['estimate']+1e-9
    analysis=check_diagnostics(diagnostics,w,n,g)
    analysis['support_audit']=support_audit(scores,roster,historical[P],main)
    ok=bool(gates[P]['passed'] and main['supported'] and main['conservative_lower']>0)
    outcome=dict(status='review_required',eligible=[P] if ok else [],proposed=P if ok else None)
    result=dict(version='r36',protocol=lock['protocol'],seed=42,draws=B,sources=n,clips=len(src),
                technical=dict(passed=True,weights=weights,old_point_error=errors,constructed=True,
                               fixed_exports=cfg['inputs']['fixed_exports'],network=cfg['inputs']['fitboth'],
                               previous={k:lock[k] for k in ('r34','r35')},
                               prior=lock['prior'],render=lock['render'],manifest=lock['r32']['manifest']),
                systems=systems,guards=guards,gates=gates,leave_source_out=leave,
                matched={P:{'simple':main}},historical_comparison=historical,m1_comparison=simple,
                paired_contrasts=contrasts,diagnostics=analysis,decision=outcome,
                coverage={k:len(values[k]['pq']) for k in ARMS},
                reverb=dict(clips=len(rev),sources=nr,paired_vs_A0=subset))
    save('result.json',result)
    save('proof.json',dict(protocol=lock['protocol'],revision=lock['revision'],role='summary',weights=weights,
         build=sha('lock36.json'),payload=sha(OUTPUT/'result.json'),gpu=False,numpy=np.__version__,
         scipy=scipy.__version__,elapsed=time.monotonic()-start))


if __name__=='__main__':
    with threadpool_limits(1):
        run()
