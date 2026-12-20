"""CPU-only merger. Calibration lock, matched validation tables, paired cluster bootstrap."""
from pathlib import Path
import argparse,hashlib,json,io,zipfile
import numpy as np,pandas as pd
from plan32 import build,PAPER19,STEPS,WARM_SHA
HERE=Path(__file__).resolve().parent
ARMS=['D032_'+a for a in 'ABCDE'];INPUT='COPY';SM='E0_GENERIC';OLD='D031_C'
METRICS=['NMSE','MR_STFT','SI_SDR','LSD_dB','Mel_SSIM','LUFS_error','side_NMSE','envelope_NMSE','clipped_region_NMSE','lag_ms','overrange_fraction']
def tasks(df):
    rec=[]
    for k in PAPER19:
        q=df[df.kind==k];v=q.groupby('method')['p19_'+k].mean()
        assert INPUT in v and SM in v and v[INPUT]>1e-10 and v[SM]>1e-10,k
        for m,x in v.items():
            rec.append(dict(degradation=k,method=m,cases=int((q.method==m).sum()),error=x,
                gain_vs_input_pct=100*(1-x/v[INPUT]),gain_vs_SM_pct=100*(1-x/v[SM]),
                dual_score_pp=100*(min(v[INPUT],v[SM])-x)/v[INPUT],
                wins_input=x<v[INPUT],wins_SM=x<v[SM],wins_both=x<min(v[INPUT],v[SM])))
    return pd.DataFrame(rec)
def ranks(t):
    return t.groupby('method').agg(macro_gain_vs_input_pct=('gain_vs_input_pct','mean'),macro_gain_vs_SM_pct=('gain_vs_SM_pct','mean'),dual_score_pp=('dual_score_pp','mean'),wins_input=('wins_input','sum'),wins_SM=('wins_SM','sum'),wins_both=('wins_both','sum')).sort_values('dual_score_pp',ascending=False)
def joint(df,metrics=('paper_task_error','NMSE','MR_STFT')):
    d=df[df.kind.isin(PAPER19)];rec=[]
    for m in sorted(set(d.method)-{INPUT,SM,'GT'}):
        vals=d[d.method==m].set_index('cache_id');a=d[d.method==INPUT].set_index('cache_id');b=d[d.method==SM].set_index('cache_id')
        assert set(vals.index)==set(a.index)==set(b.index)
        av=a.loc[vals.index,list(metrics)];bv=b.loc[vals.index,list(metrics)];v=vals[list(metrics)]
        available=v.notna().all(axis=1)&av.notna().all(axis=1)&bv.notna().all(axis=1)
        win=(v.lt(av)&v.lt(bv)).all(axis=1)&available
        rec.append(dict(method=m,joint_wins=int(win.sum()),available=int(available.sum()),cases=len(v),joint_pct=100*win.sum()/available.sum() if available.any() else np.nan))
    return pd.DataFrame(rec).set_index('method')
def gate(cal):
    rows=[]
    for m in ARMS:
        d={'method':m};flags=[]
        for part in ['calibration','stress_calibration']:
            f=cal[cal.partition==part];v=f[f.method==m];a=f[f.method==OLD];x=f[f.method==INPUT]
            assert len(v)==len(a)==len(x)
            def check(metric,subset=None,rtol=.05,atol=1e-9,ref=a):
                u=v if subset is None else v[v.kind.isin(subset)];r=ref if subset is None else ref[ref.kind.isin(subset)]
                u=u[metric].abs();r=r[metric].abs()
                # Both absent is not a passed metric. No test when the cohort does not exist.
                if len(u)==0:return
                passed=bool(u.notna().all() and r.notna().all() and u.mean()<=r.mean()*(1+rtol)+atol)
                label=f'{part}:{metric}:{subset}:{rtol}:{ref.method.iloc[0]}'
                d[label]=passed;flags.append(passed)
            for met in ['NMSE','MR_STFT']:check(met,rtol=.05 if part=='calibration' else 0.)
            if part=='stress_calibration':
                for met in ['NMSE','MR_STFT']:check(met,rtol=0.,ref=x)
            check('NMSE',['clean']);check('overrange_fraction',rtol=0,atol=1e-4)
            check('lag_ms',rtol=0,atol=2.)
            check('side_NMSE',['destereo','mono']);check('clipped_region_NMSE',['clipping'])
        rows.append(dict(**d,guard_pass=all(flags)))
    return pd.DataFrame(rows).set_index('method')
def bootstrap(val,locked):
    if locked is None:return None
    keys=[locked,OLD,INPUT,SM];tracks=sorted(val.track.unique());assert len(tracks)==12
    a=np.zeros((12,19,4));c=np.zeros_like(a)
    for i,t in enumerate(tracks):
        for j,k in enumerate(PAPER19):
            for z,m in enumerate(keys):
                q=val[(val.track==t)&(val.kind==k)&(val.method==m)]['p19_'+k]
                a[i,j,z]=q.sum();c[i,j,z]=len(q)
    rng=np.random.default_rng(32026);rows=[]
    for _ in range(10000):
        w=np.bincount(rng.integers(0,12,12),minlength=12)
        den=np.einsum('i,ijk->jk',w,c)
        if (den==0).any():continue
        e=np.einsum('i,ijk->jk',w,a)/den
        if (e[:,2]<=1e-10).any():continue
        rows.append([np.mean(100*(e[:,1]-e[:,0])/e[:,2]),np.mean(100*(np.minimum(e[:,2],e[:,3])-e[:,0])/e[:,2])])
    assert rows
    return dict(draws=len(rows),delta_vs_D031_C_ci95_pp=np.quantile(rows,[.025,.975],axis=0)[:,0].tolist(),dual_score_ci95_pp=np.quantile(rows,[.025,.975],axis=0)[:,1].tolist())
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--input',required=True);ap.add_argument('--out',default='D032_MERGED');args=ap.parse_args()
    inp=Path(args.input);out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
    h=pd.read_csv(HERE/'d031_history.csv',low_memory=False);assert len(h)==19060 and not h.duplicated(['cache_id','method']).any()
    _,plan,_=build(HERE);expected={q['cache_id']:q for q in plan};base=h[h.method==INPUT].set_index('cache_id')
    manifest=hashlib.sha256((HERE/'D032_RUNTIME_MANIFEST.json').read_bytes()).hexdigest()
    candidates=[];audits=[];packs=set();diags=[]
    for arm in 'ABCDE':
        p=inp/f'D032_{arm}_FULL_Reports.zip'
        with zipfile.ZipFile(p) as z:
            assert z.testzip() is None
            st=json.loads(z.read('FINAL_STATUS.json'));assert st['schema']=='D032_FULL_V1' and st['status']=='COMPLETE' and st['variant']==arm and st['steps']==STEPS and st['warm_sha']==WARM_SHA and st['runtime_manifest_sha']==manifest and st['anchor'] and not st['independent_test']
            for rel,hsh in st['files'].items():assert hashlib.sha256(z.read(rel)).hexdigest()==hsh,rel
            if arm in 'BDE':packs.add(st['teacher_pack_sha']);assert st['teacher_pack_sha']
            c=pd.read_csv(io.BytesIO(z.read('candidate_metrics.csv')),low_memory=False)
            assert len(c)==712 and c.cache_id.is_unique and set(c.cache_id)==set(expected) and c.method.eq('D032_'+arm).all() and c.checkpoint_sha256.eq(st['train_sha']).all()
            for r in c.to_dict('records'):
                q=expected[r['cache_id']];b=base.loc[r['cache_id']]
                assert all(r[k]==q[k] for k in ('track','kind','partition')) and all(r[k]==b[k] for k in ('input_sha256','reference_sha256'))
            d=[dict(method='D032_'+arm,**json.loads(l)) for l in z.read('gradient_diagnostics.jsonl').decode().splitlines() if l.strip()]
            assert len(d)==31 and len({q['step'] for q in d})==31
            diags+=d;audits.append(st);candidates.append(c)
    assert len(packs)==1
    df=pd.concat([h,*candidates],ignore_index=True);assert not df.duplicated(['cache_id','method']).any()
    cal=df[df.partition!='validation'];v=df[df.partition=='validation']
    ct=tasks(cal[cal.partition=='calibration']);cr=ranks(ct)
    # Historical calibration SM lacks MR-STFT. Tie-break uses available task + NMSE, not fabricated three-metric values.
    cj=joint(cal[cal.partition=='calibration'],('paper_task_error','NMSE'))
    locktable=gate(cal).join(cr).join(cj)
    locktable.to_csv(out/'calibration_lock_table.csv')
    eligible=locktable[locktable.guard_pass].reset_index().sort_values(['dual_score_pp','joint_wins','method'],ascending=[False,False,True])
    locked=None if eligible.empty else eligible.iloc[0].method
    (out/'LOCK.json').write_text(json.dumps(dict(locked=locked,rule='calibration dual score; guards vs D031_C; stress <= input and D031_C; tie task+NMSE joint then name; calibration SM MR-STFT absent'),indent=2))
    vt=tasks(v);vt.to_csv(out/'validation_19deg.csv',index=False)
    for col in ['error','gain_vs_input_pct','gain_vs_SM_pct','dual_score_pp']:
        vt.pivot(index='degradation',columns='method',values=col).reindex(PAPER19).to_csv(out/f'validation_{col}.csv')
    rank=ranks(vt).join(joint(v));rank.to_csv(out/'validation_rank.csv')
    v.groupby(['kind','method'])[METRICS].mean().to_csv(out/'validation_fidelity_by_kind.csv')
    v.groupby('method')[METRICS].mean().to_csv(out/'validation_fidelity_overall.csv')
    v[v.kind.isin(PAPER19)].groupby(['kind','method'])[['p19_'+k for k in PAPER19]].mean().to_csv(out/'validation_cross_19x19.csv')
    ct.to_csv(out/'calibration_19deg.csv',index=False)
    cal[cal.partition=='stress_calibration'].groupby(['kind','method'])[METRICS+['p19_'+k for k in PAPER19]].mean().to_csv(out/'stress_calibration.csv')
    df.to_csv(out/'all_metrics.csv',index=False);pd.DataFrame(diags).to_csv(out/'gradient_diagnostics.csv',index=False)
    result=dict(status='COMPLETE',locked=locked,bootstrap=bootstrap(v,locked),test_access=False,official_parity=False,arms=audits)
    (out/'FINAL_STATUS.json').write_text(json.dumps(result,indent=2));print('[LOCKED]',locked,'\n',rank.loc[ARMS].to_string(),'\n',result['bootstrap'])
if __name__=='__main__':main()
