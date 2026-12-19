"""Strict TRACE-B merge: compare matched cases, never merge weights or treat seeds as independent songs."""
from pathlib import Path
import io,json,hashlib,zipfile,sys,os
import numpy as np
import pandas as pd

def jb(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
def digest(x):return hashlib.sha256(jb(x)).hexdigest()
def sha_bytes(x):return hashlib.sha256(x).hexdigest()
JOBS={0:(31,[]),1:(59,[]),2:(83,[]),3:(31,['echo']),4:(31,['clip','dynamics'])}
METHODS={'COPY','DIRECT','ANTI','PHYS','UNIFIED'}
REQ={'run_identity.json','eval_plan.json','training_history.json','timing.json','case_metrics.csv','summary.csv','model_manifest.json'}

def read_bundle(path):
    p=Path(path)
    if p.is_dir():
        def rd(n):return (p/n).read_bytes()
        def names():return {x.name for x in p.iterdir() if x.is_file()}
    else:
        z=zipfile.ZipFile(p);assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
        def rd(n):return z.read(n)
        def names():return set(z.namelist())
    try:
        m=json.loads(rd('TRACE_B2_COMPLETE.json'));assert m['schema']=='D027-TRACE-B2-v1' and m['status']=='JOB_COMPLETE' and m['test_used'] is False
        assert set(m['files'])==REQ and REQ<=names()
        raw={n:rd(n) for n in REQ};assert all(sha_bytes(raw[n])==h for n,h in m['files'].items())
        i=json.loads(raw['run_identity.json']);c=i['common'];p=json.loads(raw['eval_plan.json']);job=i['job_id'];assert job in JOBS and (i['seed'],i['holdout'])==JOBS[job]
        assert m['job_id']==job and m['identity']==digest(i) and m['common_id']==digest(c) and c['test_used'] is False and c['eval_plan_sha']==digest(p)
        assert c['schema']==m['schema'] and c['mode'] in ['FULL','SMOKE','SYNTHETIC']
        if c['mode']!='SYNTHETIC':assert len(c['split']['test_reserved'])==12 and c['split']==c['reference_contract']['split']
        if c['mode']=='FULL':assert c['data_hash']==c['reference_contract']['b_data_hash'] and c['eval_plan_sha']==c['reference_contract']['b_eval_plan_sha']
        hist=json.loads(raw['training_history.json']);timing=json.loads(raw['timing.json']);assert set(hist)==set(timing)==METHODS-{'COPY'}
        assert all(h and h[-1]['step']==c['updates'] and timing[k]['updates']==c['updates'] for k,h in hist.items())
        assert set(m['checkpoints'])=={k+'.pt' for k in METHODS-{'COPY'}}
        allowed=set(c['split']['validation']);reserved=set(c['split']['test_reserved']);assert len({r['case_id'] for r in p})==len(p) and all(r['track'] in allowed and r['donor'] in allowed and r['track']!=r['donor'] and r['track'] not in reserved and r['donor'] not in reserved for r in p)
        expected=444 if c['mode']=='FULL' else 12 if c['mode']=='SMOKE' else 78
        assert len(p)==m['cases']==expected and m['rows']==expected*len(METHODS)
        d=pd.read_csv(io.BytesIO(raw['case_metrics.csv']));assert len(d)==m['rows'] and not d.duplicated(['case_id','method']).any() and set(d.method)==METHODS and set(d.case_id)=={r['case_id'] for r in p} and d.groupby('case_id').method.nunique().eq(len(METHODS)).all()
        plan={r['case_id']:r for r in p}
        for r in d[['case_id','track','donor','regime','chain','heldout_family']].drop_duplicates().itertuples(index=False):
            a=plan[r.case_id];assert (r.track,r.donor,r.regime,r.chain)==(a['track'],a['donor'],a['regime'],'+'.join(a['chain']) or 'clean') and bool(r.heldout_family)==bool(set(i['holdout'])&set(a['chain']))
        assert np.isfinite(d[['NMSE','copy_NMSE','log_spec_mse','relative_change','peak']].to_numpy()).all() and (d.NMSE>=0).all()
        q=d.pivot(index='case_id',columns='method',values='copy_NMSE');assert np.allclose(q.to_numpy(),q[['COPY']].to_numpy(),rtol=1e-7,atol=1e-10)
        assert np.allclose(d[d.method=='COPY'].NMSE,d[d.method=='COPY'].copy_NMSE,rtol=1e-7,atol=1e-10)
        assert not d.loc[(d.method=='COPY')&(d.regime!='clean'),'proxy_success'].astype(bool).any()
        model=json.loads(raw['model_manifest.json']);assert model['identity']==m['identity'] and set(model['files'])==({'run_identity.json'}|{k+'_weights.pth' for k in METHODS-{'COPY'}}) and model['files']['run_identity.json']==m['files']['run_identity.json']
        for col in ['proxy_success','harm10','proxy_defined','peak_ok','heldout_family']:
            def convert(v):
                if pd.isna(v):return np.nan
                if str(v).lower() in ('true','1','1.0'):return 1.
                if str(v).lower() in ('false','0','0.0'):return 0.
                raise ValueError('invalid boolean '+str(v))
            d[col]=d[col].map(convert)
        d['job_id']=job;d['seed']=i['seed'];return m,i,p,d,json.loads(raw['timing.json'])
    finally:
        if not p_is_dir(path):z.close()
def p_is_dir(p):return Path(p).is_dir()

def bootstrap_pair(a,b,tracks,n=2000):
    """Relative improvement of mean NMSE, paired cluster bootstrap by source track."""
    a=np.asarray(a,float);b=np.asarray(b,float);tracks=np.asarray(tracks);u=np.unique(tracks);rng=np.random.default_rng(20261214);aa=np.array([a[tracks==k].sum() for k in u]);bb=np.array([b[tracks==k].sum() for k in u]);idx=rng.integers(0,len(u),size=(n,len(u)));den=aa[idx].sum(1);num=bb[idx].sum(1);vals=(den-num)/np.maximum(den,1e-12)*100
    return (float((a.sum()-b.sum())/max(a.sum(),1e-12)*100),float(np.quantile(vals,.025)),float(np.quantile(vals,.975)))

def merge(paths,out,expected_mode='FULL'):
    by={}
    for p in paths:
        m,i,plan,d,t=read_bundle(p);job=i['job_id'];assert job not in by, f'Duplicate job {job}; mount exactly one output per job';by[job]=(m,i,plan,d,t)
    assert set(by)==set(JOBS),'Missing jobs; need all five reports'
    first=by[0];c=first[1]['common'];assert c['mode']==expected_mode
    assert all(x[0]['common_id']==first[0]['common_id'] and x[2]==first[2] for x in by.values()),'Scientific identity or evaluation plan differs'
    d=pd.concat([by[k][3] for k in sorted(by)],ignore_index=True);assert len(d)==first[0]['rows']*5
    # Input generator must produce identical inputs on every worker, up to small GPU numerical tolerance.
    q=d[d.method=='COPY'].pivot(index='case_id',columns='job_id',values='NMSE').to_numpy();assert np.allclose(q,q[:,[0]],rtol=3e-4,atol=2e-7),'COPY parity failed across devices'
    out=Path(out);out.mkdir(parents=True,exist_ok=False);d.to_csv(out/'all_case_metrics.csv',index=False)
    def agg(frame,cols):return frame.groupby(cols,dropna=False).agg(n=('case_id','size'),NMSE=('NMSE','mean'),log_spec_mse=('log_spec_mse','mean'),proxy_success=('proxy_success','mean'),harm10=('harm10','mean'),forward_transfer_NMSE=('forward_transfer_NMSE','mean'),peak_ok=('peak_ok','mean')).reset_index()
    agg(d,['job_id','regime','chain','method']).to_csv(out/'by_job_task.csv',index=False)
    agg(d,['job_id','regime','heldout_family','method']).to_csv(out/'by_job_regime.csv',index=False)
    # Three same-training-distribution seeds; average within each case before track bootstrap.
    main=d[d.job_id.isin([0,1,2])].copy();vals=['NMSE','log_spec_mse','proxy_success','harm10','forward_transfer_NMSE','peak_ok'];case=main.groupby(['case_id','track','regime','chain','method'],dropna=False)[vals].mean().reset_index()
    per=agg(case,['regime','method']);per.to_csv(out/'main_3seed_regimes.csv',index=False)
    agg(main,['seed','regime','method']).to_csv(out/'main_seed_spread.csv',index=False)
    comparisons=[]
    def compare(frame,cohort,job):
        q=frame.pivot(index=['case_id','track'],columns='method',values='NMSE').reset_index()
        for model in ['ANTI','PHYS','UNIFIED']:
            for baseline in ['COPY','DIRECT']+(['ANTI'] if model in ['PHYS','UNIFIED'] else [])+(['PHYS'] if model=='UNIFIED' else []):
                imp,lo,hi=bootstrap_pair(q[baseline],q[model],q.track);comparisons.append(dict(cohort=cohort,job=job,baseline=baseline,model=model,cases=len(q),tracks=q.track.nunique(),baseline_nmse=q[baseline].mean(),model_nmse=q[model].mean(),relative_gain_pct=imp,ci95_low=lo,ci95_high=hi,win_rate=float((q[model]<q[baseline]).mean())))
    for group,part in [('ALL_DEGRADED',case[case.regime!='clean'])]+[(g,v) for g,v in case.groupby('regime') if g!='clean']:compare(part,group,'main_3seed')
    held=d[d.job_id.isin([3,4]) & (d.heldout_family==1)];agg(held,['job_id','regime','method']).to_csv(out/'heldout_families.csv',index=False)
    for j,p in held.groupby('job_id'):compare(p,'HELDOUT_FAMILY',j)
    pd.DataFrame(comparisons).to_csv(out/'paired_main_comparisons.csv',index=False)
    agg(main[main.regime!='clean'],['method']).to_csv(out/'main_degraded.csv',index=False)
    agg(main[main.regime=='clean'],['method']).to_csv(out/'clean_controls.csv',index=False)
    # Macro regimes prevent the larger groups from dominating the mean.
    per[per.regime!='clean'].groupby('method').NMSE.mean().rename('macro_degraded_regime_NMSE').to_csv(out/'macro_regimes.csv')
    diag=[]
    for (j,m),part in d[d.method!='COPY'].groupby(['job_id','method']):
        Z=np.stack([json.loads(v) for v in part.embedding_json]);assert np.isfinite(Z).all()
        Z=Z-Z.mean(0);sv=np.linalg.svd(Z,compute_uv=False)**2;w=sv/max(sv.sum(),1e-20);rank=float(np.exp(-(w*np.log(np.maximum(w,1e-20))).sum())) if sv.sum()>1e-20 else 0.
        diag.append(dict(job_id=j,method=m,embedding_effective_rank=rank,embedding_variance_mean=float(Z.var(0).mean()),signature_MSE=part.signature_MSE.mean(),forward_transfer_NMSE=part.forward_transfer_NMSE.mean(),forward_shuffled_NMSE=part.forward_shuffled_NMSE.mean(),observation_NMSE=part.observation_NMSE.mean(),sensitivity_MSE=part.sensitivity_MSE.mean()))
    pd.DataFrame(diag).to_csv(out/'operator_diagnostics.csv',index=False)
    timing={str(k):by[k][4] for k in sorted(by)};(out/'timing.json').write_bytes(jb(timing))
    result={'schema':'D027-TRACE-B2-v1','common_id':first[0]['common_id'],'jobs':5,'mode':expected_mode,'cases_per_job':first[0]['cases'],'rows':len(d),'test_used':False,'model_weight_merge':False,'training_seeds':[31,59,83],'heldout_jobs':{'3':['echo'],'4':['clip','dynamics']},'source_reports':{str(k):by[k][0]['identity'] for k in by},'files':{p.name:sha_bytes(p.read_bytes()) for p in out.iterdir() if p.is_file()}}
    (out/'TRACE_B2_MERGE_COMPLETE.json').write_bytes(jb(result));zout=out.parent/(out.name+'_reports.zip')
    with zipfile.ZipFile(zout,'w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(out.iterdir()):z.write(p,p.name)
    print('[TRACE-B2 MERGE PASS]',zout,len(d),'rows',flush=True);return zout

def discover_legacy(root):
    root=Path(root);p=[]
    p.extend(sorted(root.rglob('TRACE_B2_*_reports.zip')))
    p.extend(x.parent for x in sorted(root.rglob('TRACE_B2_COMPLETE.json')) if x.parent.is_dir())
    # Kaggle may mount both a ZIP and its extracted source. Deduplicate only identical identities and hashes.
    by={}
    for v in p:
        m,*_=read_bundle(v);key=(m['job_id'],m['identity'],digest(m['files']));by.setdefault(key,v)
    return list(by.values())

if __name__=='__main__':merge(sys.argv[3:],sys.argv[2],sys.argv[1])
