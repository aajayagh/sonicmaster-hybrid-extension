"""Extracted-first C0/B3 CPU merger; disjoint shards vs independent training replicates."""
import hashlib,io,json,zipfile
from pathlib import Path
import numpy as np
import pandas as pd
from common import digest,sha,write_json,atomic_bytes,read_json
HERE=Path(__file__).resolve().parent; M19=read_json(HERE/'m19_contract.json'); CONTRACT=read_json(HERE/'reference_contract_b2.json')
def check(c,msg):
    if not c:raise RuntimeError(msg)
def rawsha(x):return hashlib.sha256(x).hexdigest()
def discover(root,mode):
    found={}
    def add(raw,read,where):
        mark=json.loads(raw)
        if mark.get('schema')!='TRACE-NEXT-v1' or mark.get('mode')!=mode:return
        check(mark['status']=='COMPLETE','Incomplete report '+where);files={}
        for k,h in mark['files'].items():
            check(Path(k).name==k,'Unsafe member');a=read(k);check(rawsha(a)==h,'Member SHA mismatch '+where+'/'+k);files[k]=a
        ident=json.loads(files['run_identity.json']);check(digest(ident)==mark['identity'] and digest(ident['protocol'])==mark['protocol_id'],'Report identity mismatch');job=int(mark['job']);check(job==ident['protocol']['job'] and job in range(5),'Job identity mismatch');fp=digest(mark)
        if job in found:check(found[job][0]==fp,'Ambiguous different reports for job '+str(job)+'; attach one version')
        else:found[job]=(fp,mark,ident,files,where)
    for p in sorted(root.rglob('NEXT_COMPLETE.json')):add(p.read_bytes(),lambda n,p=p:(p.parent/n).read_bytes(),str(p.parent))
    for p in sorted(root.rglob('*.zip')):
        try:
            with zipfile.ZipFile(p) as z:
                for n in z.namelist():
                    if Path(n).name=='NEXT_COMPLETE.json':
                        prefix=n[:-len('NEXT_COMPLETE.json')];add(z.read(n),lambda n,z=z,prefix=prefix:z.read(prefix+n),str(p))
        except zipfile.BadZipFile:raise RuntimeError('Bad ZIP '+str(p))
    check(set(found)==set(range(5)),'Missing jobs '+str(sorted(set(range(5))-set(found))));return found

def fd(x,y):
    # Exact trace covariance square-root via sample-space SVD, robust when n < embedding dim.
    x=np.asarray(x,dtype=np.float64);y=np.asarray(y,dtype=np.float64)
    check(x.ndim==y.ndim==2 and len(x)>1 and len(y)>1,'FAD requires cohort >=2')
    a=(x-x.mean(0))/np.sqrt(len(x)-1);b=(y-y.mean(0))/np.sqrt(len(y)-1)
    return max(0.,float(np.sum((x.mean(0)-y.mean(0))**2)+np.sum(a*a)+np.sum(b*b)-2*np.linalg.svd(a@b.T,compute_uv=False).sum()))

def run(cfg):
    mode=cfg.get('MODE','FULL');root=Path(cfg['INPUT_ROOT']);out=Path(cfg['WORK_ROOT'])/f'TRACE_C0_B3_{mode}_MERGED';out.mkdir(parents=True,exist_ok=True);jobs=discover(root,mode);frames=[];emb=[];pq=[];plans={};audit=[]
    for j,(_,mark,ident,files,where) in sorted(jobs.items()):
        p=ident['protocol'];plan=json.loads(files['plan.json']);plans[j]=plan;check(digest(plan)==p['plan_sha'],'Plan SHA mismatch');df=pd.read_csv(io.BytesIO(files['case_metrics.csv']));check(len(plan)==mark['cases'] and len(df)==mark['rows'] and not df.duplicated(['case_id','method']).any() and set(df.job_id)=={j},'Coverage mismatch');check(set(df.case_id)=={r['case_id'] for r in plan},'Missing case');
        expected=('GT','COPY44','VAE_INPUT','VAE_CLEAN','SM_GENERIC','SM_SPECIFIC') if j<2 else ('COPY44','DIRECT','OPERATOR','UNIFIED','UNIFIED_FIRST','UNIFIED_ZERO_CORRECTION') if j>2 else None
        for r in plan:
            v=df[df.case_id==r['case_id']];check(set(v.track)=={r['track']} and set(v.kind)=={r['kind']} and set(v.severity)=={r['severity']},'Case metadata mismatch')
            if expected:check(set(v.method)==set(expected),'Unexpected methods '+r['case_id'])
            else:
                e={'GT','COPY44','VAE_INPUT','VAE_CLEAN','SM_SPECIFIC','SM_SHORT_CONTEXT'}|{f'FLOW_STATE_{i:02d}' for i in range(11)}
                if r['kind'] in ('volume','destereo','small_room','big_room','mixed_room'):e|={'KNOWN_OP_1.0','KNOWN_OP_0.8','KNOWN_OP_1.2'}
                check(set(v.method)==e,'Diagnostic coverage mismatch')
            if mode=='FULL':check(all(set(v[k])=={h} for k,h in M19['wave_hashes'][r['case_id']].items()),'M19 waveform parity '+r['case_id'])
        check(p['study']==('C0' if j<3 else 'B3') and p['mode']==mode and p['m19_ref']==M19['source_report_sha256'],'Wrong study')
        df['study']=p['study'];df['run_uuid']=ident['run_uuid'];frames.append(df);audit.append(dict(job=j,identity=mark['identity'],rows=len(df),cases=len(plan),source=where,protocol=p))
        if 'clap_embeddings.json' in files:
            em=json.loads(files['clap_embeddings.json']);pr=pd.read_csv(io.BytesIO(files['pq.csv']));ex={(r['case_id'],m) for r in plan if r['severity'] in (0,2) for m in ('GT','COPY44','SM_GENERIC','SM_SPECIFIC')};check(len(em)==len(ex) and {(r['case_id'],r['method']) for r in em}==ex and len(pr)==len(ex) and set(zip(pr.case_id,pr.method))==ex,'Perceptual coverage mismatch');emb+=em;pq.append(pr)
        print('[JOB VERIFIED]',j,len(plan),len(df),flush=True)
    check(len({jobs[j][2]['protocol']['code'] for j in range(5)})==1,'Mixed runtime release')
    p3=jobs[3][2]['protocol'];p4=jobs[4][2]['protocol'];check(all(p3[k]==p4[k] for k in ('sr','samples','width','embedding','steps','pairs','methods','train_simulator','split')) and p3['seed']!=p4['seed'],'B3 training protocols differ')
    whole=plans[3];check(whole==plans[4],'B3 plans differ');check([r for i,r in enumerate(whole) if i%2==0]==plans[0] and [r for i,r in enumerate(whole) if i%2==1]==plans[1],'C0 shards do not exactly cover M19');
    if mode=='FULL':check(whole==M19['plan'],'Wrong full cohort')
    for j in (0,1):
        check(jobs[j][2]['protocol']['perceptual']==jobs[1-j][2]['protocol']['perceptual'],'Mixed perceptual config');check(('clap_embeddings.json' in jobs[j][3])==jobs[j][2]['protocol']['perceptual'],'Missing/unexpected perceptual artifacts')
    chosen=set((CONTRACT['split']['validation'] if mode=='FULL' else list(dict.fromkeys(r['track'] for r in whole)))[:2]);check(plans[2]==[r for r in whole if r['track'] in chosen and r['severity'] in (0,2)],'C0 diagnostic plan mismatch')
    # C0 is a single partitioned model run, not two seeds. B3 is two replicates on identical cases.
    a=pd.concat(frames,ignore_index=True);baseline=a[a.job_id.isin([0,1])];b3=a[a.job_id.isin([3,4])];diag=a[a.job_id==2]
    # Cross-job COPY equality in both domains, even if metrics differ due to software.
    copy=baseline[baseline.method=='COPY44'].set_index('case_id')
    for j in (3,4):
        v=b3[(b3.job_id==j)&(b3.method=='COPY44')].set_index('case_id').loc[copy.index];check(np.allclose(v.NMSE_44,copy.NMSE_44,rtol=1e-6,atol=1e-8) and np.allclose(v.NMSE_16,copy.NMSE_16,rtol=1e-6,atol=1e-8),'COPY parity')
    def target(r):
        k=r['kind'];k='destereo' if k=='mono' else k
        return r.get('err_'+k+'_44',np.nan)
    a['target_error_44']=a.apply(target,axis=1);a['group']=np.where(a.job_id<2,'C0_BASELINE',np.where(a.job_id==2,'C0_DIAGNOSTIC','B3_SEED_'+a.job_id.astype(str)))
    summary=a.groupby(['group','kind','method']).agg(cases=('case_id','size'),NMSE_44=('NMSE_44','mean'),NMSE_16=('NMSE_16','mean'),KL_44=('KL_mel_44','mean'),SSIM_44=('SSIM_logmel_44','mean'),target_error_44=('target_error_44','mean'),harm10_44=('harm10_44','mean')).reset_index()
    # Equal track weighting, two seeds averaged per case only for B3; not independent tracks.
    v=a[a.group!='C0_DIAGNOSTIC'].copy();v['comparison']=np.where(v.job_id<2,'C0','B3');v=v.groupby(['comparison','case_id','kind','track','method'],as_index=False).agg(NMSE_44=('NMSE_44','mean'),NMSE_16=('NMSE_16','mean'),target_error_44=('target_error_44','mean'),KL_44=('KL_mel_44','mean'),SSIM_44=('SSIM_logmel_44','mean'))
    comparison=v.groupby(['comparison','kind','method']).mean(numeric_only=True).reset_index();
    for n,df in [('all_case_metrics.csv',a),('by_job_kind.csv',summary),('comparison_by_kind.csv',comparison)]:atomic_bytes(out/n,df.to_csv(index=False).encode())
    # Paired cluster bootstrap by track, using identical case IDs; exploratory validation only.
    pairs=[];rng=np.random.default_rng(20261215)
    for (study,kind),g in v.groupby(['comparison','kind']):
        for metric in ('NMSE_44','target_error_44','NMSE_16'):
            z=g.pivot_table(index=['track','case_id'],columns='method',values=metric)
            if 'COPY44' not in z:continue
            for method in z.columns:
                if method=='COPY44':continue
                w=z[['COPY44',method]].dropna().groupby(level=0).mean();
                if len(w)<2 or w.COPY44.mean()<=1e-12:continue
                x=w.COPY44.to_numpy();y=w[method].to_numpy();idx=rng.integers(0,len(x),(1000,len(x)));boot=100*(1-y[idx].mean(1)/x[idx].mean(1).clip(1e-12));pairs.append(dict(study=study,kind=kind,method=method,metric=metric,tracks=len(x),reduction_pct=100*(1-y.mean()/x.mean()),ci_low=np.quantile(boot,.025),ci_high=np.quantile(boot,.975)))
    atomic_bytes(out/'paired_track_bootstrap.csv',pd.DataFrame(pairs).to_csv(index=False).encode())
    if emb:
        e={(r['case_id'],r['method']):np.array(r['embedding']) for r in emb};kinds={r['case_id']:r['kind'] for r in whole};ids=sorted({i for i,k in e});fad=[]
        for group,sub in [('ALL',ids)]+[(k,[i for i in ids if kinds[i]==k]) for k in sorted(set(kinds.values()))]:
            if len(sub)<2:continue
            for k in ('GT','COPY44','SM_GENERIC','SM_SPECIFIC'):
                fad.append(dict(kind=group,method=k,cases=len(sub),FAD_CLAP=fd([e[i,k] for i in sub],[e[i,'GT'] for i in sub])))
        atomic_bytes(out/'FAD_CLAP_severity2.csv',pd.DataFrame(fad).to_csv(index=False).encode());q=pd.concat(pq,ignore_index=True);q['kind']=q.case_id.map(kinds);atomic_bytes(out/'PQ_severity2.csv',q.to_csv(index=False).encode())
    write_json(out/'merge_audit.json',dict(mode=mode,jobs=audit,rows=len(a),m19_ref=M19['source_report_sha256'],test_used=False,perceptual_cohort='severity2+clean' if emb else None));files={p.name:p for p in out.iterdir() if p.is_file()};write_json(out/'MERGE_COMPLETE.json',{'status':'COMPLETE','rows':len(a),'files':{n:sha(p) for n,p in files.items()}});files['MERGE_COMPLETE.json']=out/'MERGE_COMPLETE.json';final=out.parent/(out.name+'_reports.zip');tmp=final.with_suffix('.tmp')
    with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_DEFLATED) as z:
        for n,p in files.items():z.write(p,n)
    tmp.replace(final);print('[MERGE COMPLETE]',len(a),final,flush=True);return final
