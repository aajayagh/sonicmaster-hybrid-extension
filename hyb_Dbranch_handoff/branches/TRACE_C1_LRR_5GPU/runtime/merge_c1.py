"""Extracted-first C1 CPU merger. Validate all reports, compute matched and clustered analyses.
No model weights or R64 needed. Held-out jobs never pooled as additional standard seeds.
"""
from pathlib import Path
import hashlib,io,json,zipfile,collections
import numpy as np
import pandas as pd
from common import digest,sha,write_json,atomic_bytes,read_json,plain
from protocol_c1 import *
HERE=Path(__file__).resolve().parent;M19=read_json(HERE/'m19_contract.json');CONTRACT=read_json(HERE/'reference_contract_b2.json')
def check(c,msg):
    if not c:raise RuntimeError(msg)
def rawsha(b):return hashlib.sha256(b).hexdigest()

def discover(root,mode):
    found={}
    def add(raw,read,where):
        mark=json.loads(raw)
        if mark.get('schema')!=SCHEMA or mark.get('mode')!=mode:return
        check(mark['status']=='COMPLETE','Incomplete report '+where);files={}
        for k,h in mark['files'].items():
            check(Path(k).name==k,'Unsafe member');a=read(k);check(rawsha(a)==h,'Member SHA mismatch '+where+'/'+k);files[k]=a
        ident=json.loads(files['run_identity.json']);check(digest(ident)==mark['identity'] and digest(ident['protocol'])==mark['protocol_id'],'Identity mismatch');j=int(mark['job']);check(j in JOBS and ident['protocol']['job']==j,'Job mismatch');fp=digest(mark)
        if j in found:check(found[j][0]==fp,'Conflicting reports for J'+str(j)+'; keep a single completed UUID')
        else:found[j]=(fp,mark,ident,files,where)
    for p in sorted(root.rglob('TRACE_C1_COMPLETE.json')):add(p.read_bytes(),lambda n,p=p:(p.parent/n).read_bytes(),str(p.parent))
    def walk(z,where,depth=0):
        check(depth<=2,'Too many ZIP levels '+where)
        for n in z.namelist():
            if Path(n).name=='TRACE_C1_COMPLETE.json':
                prefix=n[:-len('TRACE_C1_COMPLETE.json')];add(z.read(n),lambda k,z=z,prefix=prefix:z.read(prefix+k),where+'!'+prefix)
        if depth<2:
            for n in z.infolist():
                if n.filename.lower().endswith('_reports.zip') and n.file_size<128*1024**2:
                    with zipfile.ZipFile(io.BytesIO(z.read(n))) as sub:walk(sub,where+'!'+n.filename,depth+1)
    for p in sorted(root.rglob('*.zip')):
        # Reports ZIPs and enclosing bundles are supported, extracted folders are primary.
        with zipfile.ZipFile(p) as z:walk(z,str(p))
    check(set(found)==set(JOBS),'Missing jobs '+str(sorted(set(JOBS)-set(found))));return found

def rank(z):
    z=np.asarray(z,dtype=float);s=np.linalg.svd(z-z.mean(0),compute_uv=False);p=s*s
    if p.sum()<1e-15:return 0.
    p=p[p>0]/p.sum();return float(np.exp(-np.sum(p*np.log(p))))
def boot(df,base,arm,metric):
    piv=df.pivot_table(index=['track','case_id'],columns='method',values=metric,aggfunc='mean')
    if base not in piv or arm not in piv:return None
    w=piv[[base,arm]].dropna().groupby(level=0).mean();
    if len(w)<2:return None
    a=w[base].to_numpy();b=w[arm].to_numpy();d=a-b;idx=np.random.default_rng(61215).integers(0,len(w),(4000,len(w)));v=d[idx].mean(1)
    rat=100*(1-b[idx].mean(1)/np.maximum(a[idx].mean(1),1e-12))
    return dict(tracks=len(w),base=base,arm=arm,metric=metric,base_mean=float(a.mean()),arm_mean=float(b.mean()),delta=float(d.mean()),delta_lo=float(np.quantile(v,.025)),delta_hi=float(np.quantile(v,.975)),reduction_pct=float(100*(1-b.mean()/a.mean())) if a.mean()>1e-12 else None,pct_lo=float(np.quantile(rat,.025)) if a.mean()>1e-12 else None,pct_hi=float(np.quantile(rat,.975)) if a.mean()>1e-12 else None,tracks_win=int((d>0).sum()))

def verify_coverage(df,plan,methods,meta):
    check(len(df)==len(plan)*len(methods) and not df.duplicated(['case_id','method']).any() and set(df.case_id)=={r['case_id'] for r in plan},'Coverage mismatch')
    gr={k:v for k,v in df.groupby('case_id',sort=False)}
    for r in plan:
        a=gr[r['case_id']];check(set(a.method)==set(methods),'Methods mismatch '+r['case_id']);check(all(set(a[k])=={r[k]} for k in meta),'Metadata mismatch '+r['case_id']);check(all(a[k].nunique()==1 for k in ('input_sha','gt_sha')),'Within-case hash mismatch')
    return gr

def compare_hashes(a,b,cols):
    for k in cols:check(a[k].equals(b[k]),'Cross-job waveform hash mismatch '+k)

def diag_analysis(diag,cal,job,held):
    records=[];retr=[];probe=[];bytrack=collections.defaultdict(list)
    for r in diag:bytrack[r['track']].append(r)
    tracks=list(bytrack)
    for r in diag:
        cand=bytrack[tracks[(tracks.index(r['track'])+1)%len(tracks)]];z=np.asarray(r['z']);raw=np.asarray(r['raw_descriptor']);ds=[np.mean(((z-np.asarray(q['z']))/np.asarray(cal['z_pred_std']))**2) for q in cand];rs=[np.mean(((raw-np.asarray(q['raw_descriptor']))/np.asarray(cal['raw_std']))**2) for q in cand];zt=np.asarray(r['z_truth']);families=set(r['family'].split('+'));isheld=bool(families&set(held));rec=dict(job_id=job,case_id=r['case_id'],track=r['track'],op_id=r['op_id'],family=r['family'],regime=r['regime'],heldout=isheld,signature_MSE=float(np.mean((z-zt)**2)),signature_prior_MSE=float(np.mean((np.asarray(cal['z_prior'])-zt)**2)),retrieval_code=int(cand[int(np.argmin(ds))]['op_id']==r['op_id']),retrieval_raw=int(cand[int(np.argmin(rs))]['op_id']==r['op_id']),retrieval_chance=1/len(cand),donor_track=cand[0]['track']);records.append(rec)
        for q in r['probes']:
            v={**{k:rec[k] for k in ('job_id','case_id','track','op_id','family','regime','heldout')},**q};
            for k in ('s','d'):
                e=v[k+'_mean']-v[k+'_truth'];sg=v[k+'_sigma'];ss=sg*cal['scale'][k];v.update({k+'_abs_error':abs(e),k+'_prior_abs_error':abs(cal['means'][k][v['cell']]-v[k+'_truth']),k+'_coverage90_raw':abs(e)<=1.6448536*sg,k+'_coverage90_cal':abs(e)<=1.6448536*ss,k+'_nll_raw':.5*(e/sg)**2+np.log(sg),k+'_nll_cal':.5*(e/ss)**2+np.log(ss)})
            v['eps_difference']=None if v['s_half_eps'] is None else abs(v['s_half_eps']-v['s_truth']);probe.append(v)
    return records,probe,dict(job_id=job,effective_rank_pred=rank([r['z'] for r in diag]),effective_rank_truth=rank([r['z_truth'] for r in diag]),dimension=Z,calibration_cases=cal['n_cases'],s_scale=cal['scale']['s'],d_scale=cal['scale']['d'])

def run(cfg):
    mode=cfg['MODE'];root=Path(cfg['INPUT_ROOT']);out=Path(cfg['WORK_ROOT'])/f'TRACE_C1_{mode}_MERGED';out.mkdir(parents=True,exist_ok=True);jobs=discover(root,mode);ms=[];ps=[];ds=[];probes=[];ranks=[];audits=[];protocols=[];hashbase=None;panelbase=None;plans=None
    for j,(_,mark,ident,f,where) in sorted(jobs.items()):
        p=ident['protocol'];seed,held=JOBS[j];check(p['study']==SCHEMA and p['mode']==mode and p['seed']==seed and p['heldout']==list(held) and p['allowed']==[a for a in FAMILIES if a not in held] and p['legacy_test_excluded'],'Protocol mismatch');check(p['m19_ref']==M19['source_report_sha256'],'Historical cohort mismatch');check(p['code']==cfg['CODE_ID'],'Wrong C1 release');check(p['panel_reference']=='numpy_float64_grid_2^-20_nonidentity','Wrong panel reference');check(p['arms']==list(ARMS) and p['m19_methods']==list(EVAL) and p['panel_methods']==list(PANEL_METHODS),'Arms mismatch');
        if mode=='FULL':check(p['split']==CONTRACT['split'] and p['sr']==44100 and p['samples']==176400 and p['block']==4410 and p['encoder_updates']==1200 and p['restorer_updates']==1200 and p['pairs']==2 and p['probes']==4,'FULL protocol mismatch')
        plan=json.loads(f['m19_plan.json']);panel=json.loads(f['panel_plan.json']);check(digest(plan)==p['plan_sha'] and digest(panel)==p['panel_sha'],'Plan hash mismatch');check(panel==panel_plan(p['split']['validation'],mode),'Wrong panel design')
        if mode=='FULL':check(plan==M19['plan'],'M19 plan mismatch')
        if plans is None:plans=(plan,panel)
        else:check(plans==(plan,panel),'Cross-job plan mismatch')
        calplan=[r for r in panel_plan(p['split']['calibration'],mode) if r['regime'] in ('identity','id') and set(t['family'] for t in r['chain'])<=set(p['allowed'])];check(digest(calplan)==p['calibration_sha'],'Calibration plan mismatch');hist=json.loads(f['training_history.json']);check(set(hist)=={'ENCODER',*ARMS} and all(hist[k][-1]['step']==(p['encoder_updates'] if k=='ENCODER' else p['restorer_updates']) and all(np.isfinite(r['loss']) for r in hist[k]) for k in hist),'Incomplete training');check(all(set(hist[k][-1]['exposure'])<=set(p['allowed'])|{'identity'} for k in hist) and all(hist[k][-1]['exposure']==hist['DIRECT'][-1]['exposure'] for k in ARMS),'Training exposure mismatch or heldout leakage');man=json.loads(f['model_manifest.json']);check(man['schema']==SCHEMA and man['identity']==mark['identity'] and man['run_uuid']==ident['run_uuid'] and set(man['files'])=={'run_identity.json',*[k+'_weights.pth' for k in ('ENCODER',*ARMS)]} and man['files']['run_identity.json']==rawsha(f['run_identity.json']),'Model manifest mismatch');a=json.loads(f['audit.json']);check(a['updates']==p['encoder_updates']+len(ARMS)*p['restorer_updates'] and a['training_family_exclusion']==list(held) and not a['legacy_test_used_in_this_run'],'Audit mismatch')
        m=pd.read_csv(io.BytesIO(f['m19_metrics.csv']));v=pd.read_csv(io.BytesIO(f['panel_metrics.csv']));mg=verify_coverage(m,plan,EVAL,('track','kind','severity','seed'));pg=verify_coverage(v,panel,PANEL_METHODS,('track','op_id','family','regime'));check(len(m)==mark['m19_rows'] and len(v)==mark['panel_rows'] and set(m.job_id)=={j} and np.isfinite(m.NMSE_44).all() and np.isfinite(v.NMSE).all(),'Invalid metric rows')
        if mode=='FULL':
            for r in plan:check(all(set(mg[r['case_id']][k])=={h} for k,h in M19['wave_hashes'][r['case_id']].items()),'M19 waveform mismatch '+r['case_id'])
        diag=json.loads(f['representation_diagnostics.json']);calrecords=json.loads(f['calibration_records.json']);cal=json.loads(f['calibration.json']);check(len(diag)==len(panel) and len(calrecords)==len(calplan) and cal['n_cases']==len(calplan) and cal['n_probes']==len(calplan)*p['probes'],'Diagnostic/calibration count mismatch')
        for records,pl in ((diag,panel),(calrecords,calplan)):
            for r,t in zip(records,pl):
                check(all(r[k]==t[k] for k in ('case_id','track','op_id','family','regime')) and len(r['z'])==Z and len(r['z_truth'])==Z and len(r['probes'])==p['probes'] and np.isfinite(np.asarray(r['z']+r['z_truth'])).all(),'Diagnostic metadata/shape mismatch')
                for q in r['probes']:check(0<=q['cell']<C and 0<=q['tile']<p['samples']//p['block'] and all(np.isfinite(q[k]) for k in ('s_truth','s_mean','s_sigma','d_truth','d_mean','d_sigma')) and q['s_sigma']>0 and q['d_sigma']>0,'Invalid probe')
                if records is diag:check(all(set(pg[r['case_id']][k])=={r[k]} for k in ('input_sha','gt_sha')),'Panel diagnostic waveform mismatch')
        # Verify donor/mismatch information in each diagnostic arm.
        for r in panel:
            vcase=pg[r['case_id']].set_index('method');check(vcase.loc['LRR_DONOR','source_code_op']==r['op_id'] and vcase.loc['LRR_DONOR','source_code_track']!=r['track'] and vcase.loc['LRR_MISMATCH','source_code_op']!=r['op_id'] and vcase.loc['LRR_MISMATCH','source_code_track']==r['track'],'Code intervention mismatch')
        mc=m[m.method=='COPY44'].sort_values('case_id').set_index('case_id');pc=v[v.method=='COPY44'].sort_values('case_id').set_index('case_id')
        if hashbase is None:hashbase=mc;panelbase=pc
        else:
            compare_hashes(mc,hashbase,('input_sha','gt_sha','input16_sha'));compare_hashes(pc,panelbase,('input_sha','gt_sha'));check(np.allclose(mc.NMSE_44,hashbase.NMSE_44,rtol=1e-6,atol=1e-8) and np.allclose(pc.NMSE,panelbase.NMSE,rtol=1e-6,atol=1e-8),'COPY metric mismatch')
        def target(r):return r.get('err_'+('destereo' if r.kind=='mono' else r.kind)+'_44',np.nan)
        m['target_error_44']=m.apply(target,axis=1);m['job_id']=j;v['job_id']=j;v['heldout']=v.family.apply(lambda k:bool(set(k.split('+'))&set(held)));ms.append(m);ps.append(v);dr,pr,rr=diag_analysis(diag,cal,j,held);ds+=dr;probes+=pr;ranks.append(rr);protocols.append(p);audits.append(dict(job=j,identity=mark['identity'],run_uuid=ident['run_uuid'],source=where,m19_rows=len(m),panel_rows=len(v),audit=a));print('[JOB VERIFIED]',j,len(m),len(v),len(dr),len(pr),flush=True)
    check(len({p['code'] for p in protocols})==1,'Mixed runtime release');check(all(all(p[k]==protocols[0][k] for k in ('mode','sr','samples','block','width','encoder_width','encoder_updates','restorer_updates','pairs','probes','split')) for p in protocols),'Mixed training protocol')
    m=pd.concat(ms,ignore_index=True);v=pd.concat(ps,ignore_index=True);m['harm10_44']=m['harm10_44'].astype(float);v['harm10']=v['harm10'].astype(float);dr=pd.DataFrame(ds);pr=pd.DataFrame(probes);ranks=pd.DataFrame(ranks)
    def save(n,x):atomic_bytes(out/n,x.to_csv(index=False).encode())
    save('m19_all.csv',m);save('panel_all.csv',v);save('representation_cases.csv',dr);save('probe_cases.csv',pr);save('effective_rank.csv',ranks)
    def msumm(a,by):return a.groupby(by,dropna=False).agg(cases=('case_id','size'),NMSE_44=('NMSE_44','mean'),NMSE_16=('NMSE_16','mean'),KL_44=('KL_mel_44','mean'),SSIM_44=('SSIM_logmel_44','mean'),target_error_44=('target_error_44','mean'),harm10_44=('harm10_44','mean')).reset_index()
    save('m19_by_job_kind.csv',msumm(m,['job_id','kind','method']));save('m19_degraded_by_job.csv',msumm(m[m.kind!='clean'],['job_id','method']));save('m19_clean_by_job.csv',msumm(m[m.kind=='clean'],['job_id','method']));save('panel_by_job_regime.csv',v.groupby(['job_id','regime','heldout','method']).agg(cases=('case_id','size'),NMSE=('NMSE','mean'),harm10=('harm10','mean'),obs_NMSE=('observed_NMSE_privileged','mean')).reset_index())
    save('operator_by_regime.csv',dr.groupby(['job_id','regime','heldout']).agg(cases=('case_id','size'),signature_MSE=('signature_MSE','mean'),prior_MSE=('signature_prior_MSE','mean'),retrieval_code=('retrieval_code','mean'),retrieval_raw=('retrieval_raw','mean'),chance=('retrieval_chance','mean')).reset_index())
    pm=['s_abs_error','s_prior_abs_error','s_coverage90_raw','s_coverage90_cal','s_nll_raw','s_nll_cal','d_abs_error','d_prior_abs_error','d_coverage90_raw','d_coverage90_cal','d_nll_raw','d_nll_cal','eps_difference'];save('probe_by_regime.csv',pr.groupby(['job_id','regime','heldout'])[pm].mean().reset_index());save('probe_by_band_side.csv',pr.groupby(['job_id','cell','heldout'])[pm].mean().reset_index());save('probe_by_family.csv',pr.groupby(['job_id','family','heldout'])[pm].mean().reset_index())
    boots=[]
    def add(a,scope,kind,metric,pairs):
        for base,arm in pairs:
            row=boot(a,base,arm,metric)
            if row:boots.append(dict(scope=scope,kind=kind,**row))
    pairs=[('COPY44',k) for k in ARMS]+[('DIRECT','OPERATOR'),('OPERATOR','DISTORTION'),('DISTORTION','LRR'),('LRR','LRR_NEUTRAL'),('LRR','LRR_PERMUTE')]
    for scope,subset in [('standard_three_seeds',m[m.job_id<3])]+[(f'J{j}',m[m.job_id==j]) for j in JOBS]:
        add(subset[subset.kind!='clean'],scope,'all_degraded','NMSE_44',pairs)
        for k,g in subset[subset.kind!='clean'].groupby('kind'):
            add(g,scope,k,'NMSE_44',pairs[:7]);add(g,scope,k,'target_error_44',[('COPY44',k) for k in ARMS]+[('DISTORTION','LRR')])
    for j,g in v.groupby('job_id'):
        for kind,h in [('all_nonidentity',g[g.regime!='identity']),('heldout_family',g[g.heldout])]:
            if len(h):add(h,f'panel_J{j}',kind,'NMSE',pairs+[('LRR_DONOR','LRR_MISMATCH'),('LRR','LRR_DONOR')])
    save('paired_track_bootstrap.csv',pd.DataFrame(boots))
    # Compare actual measured C0/B3 baselines, frozen and verified when building release.
    if mode=='FULL':
        hist=pd.read_csv(HERE/'historical_m19.csv');hmeta=read_json(HERE/'historical_m19.json');check(sha(HERE/'historical_m19.csv')==hmeta['sha256'],'Historical baseline tampered');hc=hist[hist.method=='C0_COPY44'].set_index('case_id').sort_index();compare_hashes(hc,hashbase,('input_sha','gt_sha','input16_sha'));check(np.allclose(hc.NMSE_44,hashbase.NMSE_44,rtol=1e-6,atol=1e-8),'Historical COPY mismatch');now=m[(m.job_id<3)&m.method.isin(ARMS)].groupby(['case_id','track','kind','method'],as_index=False)[['NMSE_44','NMSE_16','KL_mel_44','SSIM_logmel_44','target_error_44','harm10_44']].mean(numeric_only=True);now.method='C1_'+now.method;both=pd.concat([hist,now],ignore_index=True);save('historical_comparison.csv',both[both.kind!='clean'].groupby('method')[['NMSE_44','NMSE_16','KL_mel_44','SSIM_logmel_44','harm10_44']].mean().reset_index());save('historical_by_kind.csv',both.groupby(['kind','method'])[['NMSE_44','NMSE_16','KL_mel_44','SSIM_logmel_44','target_error_44','harm10_44']].mean().reset_index())
    # Locked screening thresholds, not publication criteria. All standard seeds, not heldout pooled.
    std=m[(m.job_id<3)&(m.kind!='clean')];mean=std.groupby('method').NMSE_44.mean();cmp=boot(std,'DISTORTION','LRR','NMSE_44');reprs=dr[dr.job_id<3];s=pr[pr.job_id<3];seeds={str(j):bool(q[q.method=='LRR'].NMSE_44.mean()<q[q.method=='DISTORTION'].NMSE_44.mean()) for j,q in std.groupby('job_id')};hold={}
    for j in (3,4):
        a=v[(v.job_id==j)&v.heldout];b=pr[(pr.job_id==j)&pr.heldout];hold[str(j)]=dict(LRR_NMSE=float(a[a.method=='LRR'].NMSE.mean()),DISTORTION_NMSE=float(a[a.method=='DISTORTION'].NMSE.mean()),s_MAE=float(b.s_abs_error.mean()),s_prior_MAE=float(b.s_prior_abs_error.mean()))
    sens_gain=float(1-s.s_abs_error.mean()/max(s.s_prior_abs_error.mean(),1e-12));checks=dict(signature_beats_prior=bool(reprs.signature_MSE.mean()<reprs.signature_prior_MSE.mean()),retrieval_beats_raw_and_chance=bool(reprs.retrieval_code.mean()>max(reprs.retrieval_raw.mean(),reprs.retrieval_chance.mean())),sensitivity_MAE_gain_ge_15pct=sens_gain>=.15,calibrated_coverage_80_to_95pct=.8<=s.s_coverage90_cal.mean()<=.95,lrr_gain_ge_5pct=bool(1-mean['LRR']/max(mean['DISTORTION'],1e-12)>=.05),paired_delta_CI_positive=bool(cmp and cmp['delta_lo']>0),all_standard_seeds_improve=all(seeds.values()),heldout_LRR_not_worse=all(t['LRR_NMSE']<=t['DISTORTION_NMSE'] for t in hold.values()),heldout_sensitivity_beats_prior=all(t['s_MAE']<t['s_prior_MAE'] for t in hold.values()),harm_le_5pct=bool(std[std.method=='LRR'].harm10_44.mean()<=.05),clean_NMSE_le_0_001=bool(m[(m.job_id<3)&(m.kind=='clean')&(m.method=='LRR')].NMSE_44.mean()<=.001))
    # Target metrics must not be averaged across incompatible units. Count each applicable kind with paired mean no worse.
    q=std.groupby(['kind','method']).target_error_44.mean().unstack();q=q[['LRR','DISTORTION']].dropna();checks['target_majority_not_worse']=bool(len(q)>0 and (q.LRR<=q.DISTORTION).mean()>=.5)
    copy_gain=float(1-mean['LRR']/max(mean['COPY44'],1e-12));lrr_std=std[std.method=='LRR'];success=float((lrr_std.NMSE_44<=.9*lrr_std.copy_NMSE_44).mean());restoration_checks=dict(copy_nmse_reduction_ge_15pct=copy_gain>=.15,waveform_success_ge_60pct=success>=.60,harm_le_5pct=checks['harm_le_5pct'],clean_NMSE_le_0_001=checks['clean_NMSE_le_0_001']);screen=dict(restoration_screen=restoration_checks,standard_copy_NMSE_reduction=copy_gain,waveform_success_rate=success,status=('SYNTHETIC_TECHNICAL_ONLY' if mode=='SYNTHETIC' else 'SCREEN_PASS' if all(checks.values()) else 'SCREEN_NOT_MET'),checks=checks,per_seed_LRR_improves=seeds,heldout=hold,standard_sensitivity_MAE_gain=sens_gain,standard_lrr_vs_distortion=cmp,notes='Proposed feasibility screen, not sufficient for publication; inspect family-level and source-level errors. No independent test, pretrained flow, mastering, FAD/PQ or listening test.')
    write_json(out/'C1_SCREEN.json',screen);write_json(out/'merge_audit.json',dict(schema=SCHEMA,mode=mode,jobs=audits,m19_rows=len(m),panel_rows=len(v),probes=len(pr),historical_test_excluded=True,standard_seeds=[31,59,83],heldout_seeds=[83,83]));files={p.name:p for p in out.iterdir() if p.is_file() and p.name!='MERGE_COMPLETE.json'};write_json(out/'MERGE_COMPLETE.json',dict(schema=SCHEMA,status='COMPLETE',mode=mode,m19_rows=len(m),panel_rows=len(v),files={k:sha(p) for k,p in files.items()}));files['MERGE_COMPLETE.json']=out/'MERGE_COMPLETE.json';final=out.parent/(out.name+'_reports.zip');tmp=final.with_suffix('.tmp')
    with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_DEFLATED) as z:
        for n,p in files.items():z.write(p,n)
    tmp.replace(final);print('[MERGE COMPLETE]',len(m),len(v),len(pr),screen['status'],final,flush=True);return final
