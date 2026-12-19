"""CPU-only verified merge of five independent TRACE-A report bundles."""
from pathlib import Path,PurePosixPath
import hashlib,io,json,zipfile,uuid,time
import numpy as np
import pandas as pd
from common import digest,sha,write_json,read_json,atomic_csv,heartbeat,plain
from trace_policy import METHODS,POLICY
from trace_checkpoint import zip_atomic
SCHEMA='D027-TRACE-A-v1'
N_SHARDS=5

class Source:
    def __init__(self,path,iszip):self.path=Path(path);self.iszip=iszip
    def read(self,name):
        p=PurePosixPath(name)
        if p.is_absolute() or '..' in p.parts or '\\' in name:raise ValueError('Unsafe artifact path')
        if self.iszip:
            with zipfile.ZipFile(self.path) as z:return z.read(name)
        return self.path.joinpath(*p.parts).read_bytes()
    def json(self,name):return json.loads(self.read(name))


def discover(root,overrides,mode):
    if overrides:
        paths=[Path(p) for p in overrides];items=[Source(p,p.is_file()) for p in paths]
    else:
        items=[Source(p.parent,False) for p in Path(root).rglob('TRACE_A_SHARD_COMPLETE.json')]
        items.extend(Source(p,True) for p in Path(root).rglob('*.zip') if 'trace_a_' in p.name.casefold() and '_reports' in p.name.casefold())
    by={};rejected=[]
    for src in items:
        try:
            m=src.json('TRACE_A_SHARD_COMPLETE.json')
            if m.get('schema')!=SCHEMA or m.get('mode')!=mode or m.get('status')!=f'SHARD_{mode}_LOCAL_COMPLETE' or m.get('test_used') is not False:continue
            idx=m.get('shard');assert type(idx) is int and 0<=idx<N_SHARDS
            key=(m['common_id'],idx);finger=digest(m)
            if key in by and by[key][0]!=finger:raise RuntimeError('Conflicting complete shards for '+str(key))
            by[key]=(finger,src,m)
        except Exception as e:
            rejected.append((str(src.path),str(e)))
    if rejected:raise RuntimeError('Invalid/conflicting TRACE shard sources: '+str(rejected[:8]))
    identities={k[0] for k in by}
    if len(identities)!=1:raise RuntimeError(f'Expected exactly one common run identity; found {len(identities)}. Specify SHARD_OVERRIDES.')
    common=next(iter(identities));missing=set(range(N_SHARDS))-{k[1] for k in by}
    if missing:raise RuntimeError('Missing COMPLETE shards '+str(sorted(missing)))
    return [(by[(common,i)][1],by[(common,i)][2]) for i in range(N_SHARDS)]


def verify_shards(entries,mode,build):
    units=[];allseen=set();common=None;identity=None;allplan=None;hardware=[]
    for src,m in entries:
        files=m['files'];required={'run_identity.json','shard_plan.json','case_metrics.csv','checkpoint_policy.json'}
        if not required<=set(files):raise RuntimeError('Incomplete shard file manifest')
        blobs={name:src.read(name) for name in files}
        for name,data in blobs.items():
            if hashlib.sha256(data).hexdigest()!=files[name]:raise RuntimeError('File SHA mismatch: '+name)
        ri=json.loads(blobs['run_identity.json']);plan=json.loads(blobs['shard_plan.json']);idx=m['shard'];ident=ri['identity'];co=digest(ident);rid=digest({'common_id':co,'shard':idx})
        if co!=m['common_id'] or co!=ri['common_id'] or rid!=m['run_id'] or rid!=ri['run_id'] or ri['shard']!=idx or plan['shard']!=idx:raise RuntimeError('Run/shard identity mismatch')
        if ident['build']!=build or ident['mode']!=mode or ident['policy']!=POLICY or ident['test_used'] is not False:raise RuntimeError('Build, mode, science protocol, or test flag mismatch')
        if common is None:common=co;identity=ident;allplan=plan['all_rows']
        if common!=co or identity!=ident or allplan!=plan['all_rows']:raise RuntimeError('Mixed shard identities or plans')
        if plan['assignments']!=ident['assignments']:raise RuntimeError('Shard assignments mismatch')
        expected=ident['assignments'][idx];rows=plan['rows'];rowmap={r['cache_id']:r for r in rows}
        if expected!=m['case_ids'] or expected!=[r['cache_id'] for r in rows] or len(expected)!=m['cases'] or set(expected)&allseen:raise RuntimeError('Shard case coverage/overlap mismatch')
        if {k for k in files if k.startswith('units/')}!={f'units/{k}.json' for k in expected}:raise RuntimeError('Unit inventory mismatch')
        for cid in expected:
            u=json.loads(blobs[f'units/{cid}.json']);r=rowmap[cid]
            if u['schema']!=SCHEMA or u['run_id']!=rid or u['case_id']!=cid or u['row']!={k:r[k] for k in ('cache_id','case','track','kind','partition','severity')}:raise RuntimeError('Invalid unit identity: '+cid)
            if u['row']['track'] in ident['split']['test_reserved']:raise RuntimeError('Reserved track accessed')
            if u['reference_sha256']!=r['reference_sha256']:raise RuntimeError('Reference provenance mismatch: '+cid)
            if u['latent_origin']=='BANK_EXACT' and u['input_sha256']!=r['input_sha256']:raise RuntimeError('Invalid cached input use: '+cid)
            if u['latent_origin'] not in ('BANK_EXACT','FRESH_NATIVE_NUMERIC_AUDIT'):raise RuntimeError('Unknown latent provenance')
            rr=u['records']
            if len(rr)!=len(METHODS) or {v['method'] for v in rr}!=set(METHODS):raise RuntimeError('Incomplete method coverage: '+cid)
            for rec in rr:
                if any(rec[k]!=u['row'][k] for k in u['row']):raise RuntimeError('Metric metadata mismatch')
                if rec['status'] not in ('EVALUATED','CLEAN_CONTROL','UNAVAILABLE_OR_FAILED'):raise RuntimeError('Invalid evaluation status')
                val=rec.get('NMSE')
                if rec['status']=='UNAVAILABLE_OR_FAILED':
                    if val is not None or rec.get('success') is not False:raise RuntimeError('Failed result has fabricated score')
                elif not isinstance(val,(float,int)) or not np.isfinite(val) or val<0:raise RuntimeError('Invalid core NMSE')
                if rec['method'].startswith('TRACE_') and r['kind']!='clean' and rec['status']!='UNAVAILABLE_OR_FAILED' and (rec.get('raw_copy') or rec.get('effective_copy') or not rec.get('success')):raise RuntimeError('Invalid degraded TRACE output')
            units.append(u)
        allseen.update(expected)
        if m['records']!=len(expected)*len(METHODS):raise RuntimeError('Incorrect record count')
        # The unit JSON is authoritative; ensure the published CSV has exactly the same keys.
        csv=pd.read_csv(io.BytesIO(blobs['case_metrics.csv']))
        if len(csv)!=m['records'] or csv.duplicated(['cache_id','method']).any() or set(zip(csv.cache_id,csv.method))!={(cid,k) for cid in expected for k in METHODS}:raise RuntimeError('Shard CSV key coverage mismatch')
        hardware.append({'shard':idx,'cases':len(expected),'gpu_name':ri.get('gpu_name'),'gpu_capability':ri.get('gpu_capability'),'source':str(src.path)})
        print('[MERGE SHARD VERIFIED]',idx,len(expected),flush=True)
    if len(allseen)!=len(allplan) or allseen!={r['cache_id'] for r in allplan}:raise RuntimeError('Global plan coverage mismatch')
    if mode=='FULL' and (len(allseen)!=438 or sorted(map(len,identity['assignments']))!=[87,87,88,88,88]):raise RuntimeError('FULL requires all 438 unique cases')
    if mode=='FULL' and pd.Series([u['row']['partition'] for u in units]).value_counts().to_dict()!={'validation':198,'fit':180,'calibration':60}:raise RuntimeError('Unexpected study partition counts')
    return units,identity,common,hardware


def flatten(units):
    rows=[]
    for u in units:
        for r in u['records']:
            out={k:v for k,v in r.items() if not isinstance(v,(dict,list))}
            for k,v in r.items():
                if isinstance(v,(dict,list)):out[k+'_json']=json.dumps(plain(v),sort_keys=True,separators=(',',':'))
            rows.append(out)
    return pd.DataFrame(rows)


def summaries(df):
    def one(g):
        ok=g.NMSE.notna();deg=g.kind.ne('clean');scored=g[ok];d=g[deg];d_ok=d.NMSE.notna()
        v={'cases':len(g),'available':int(ok.sum()),'failed_or_unavailable':int((~ok).sum()),'coverage':float(ok.mean()),'degraded_cases':int(deg.sum()),'degraded_available':int(d_ok.sum()),'success_degraded_all':float(d.success.eq(True).mean()) if len(d) else np.nan,'raw_copy_degraded_available':float(d.loc[d_ok,'raw_copy'].eq(True).mean()) if d_ok.any() else np.nan,'effective_copy_degraded_available':float(d.loc[d_ok,'effective_copy'].eq(True).mean()) if d_ok.any() else np.nan}
        for k in ('NMSE','SDR_dB','SI_SDR_dB','complex_stft_nmse','magnitude_stft_nmse','phase_error','rms_error_dB','mid_NMSE','side_NMSE','redeg_NMSE','preserved_region_NMSE','corrupted_region_NMSE','artifact_reduction'):
            if k in scored:v['mean_'+k]=float(pd.to_numeric(scored[k],errors='coerce').mean())
        return v
    outputs=[]
    for part,p in [('ALL',df),*list(df.groupby('partition',sort=True))]:
        for kind,q in [('ALL',p),*list(p.groupby('kind',sort=True))]:
            for method,g in q.groupby('method',sort=True):outputs.append({'partition':part,'kind':kind,'method':method,**one(g)})
    return pd.DataFrame(outputs)


def comparisons(df):
    pairs=[('GLOBAL_CONVEX_NO_INPUT','GLOBAL_NO_COPY'),('GLOBAL_CONVEX_WITH_INPUT','GLOBAL_WITH_COPY'),('LOCAL_TIME_NO_INPUT','GLOBAL_NO_COPY'),('LOCAL_TIME_WITH_INPUT','GLOBAL_WITH_COPY'),('TF_NO_INPUT','GLOBAL_NO_COPY'),('TF_WITH_INPUT','GLOBAL_WITH_COPY'),('TF_WITH_INPUT','TF_NO_INPUT'),('MID_SIDE_ORACLE','GLOBAL_WITH_COPY'),('TRACE_CONSTRAINED_ORACLE','GLOBAL_NO_COPY'),('TRACE_CONSTRAINED_ORACLE','E0_SPECIFIC'),('TRACE_PRIVILEGED_ORACLE','TRACE_CONSTRAINED_ORACLE'),('TRACE_PRIVILEGED_ORACLE','E0_SPECIFIC'),('OPERATOR_PRIOR','TF_WITH_INPUT'),('RECOVERABILITY_ORACLE','TF_WITH_INPUT')]
    rng=np.random.default_rng(20261214);out=[]
    for part,p in [('ALL',df),*list(df.groupby('partition',sort=True))]:
        p=p[p.kind!='clean']
        for kind,q in [('ALL',p),*list(p.groupby('kind',sort=True))]:
            for a,b in pairs:
                aa=q[q.method==a][['cache_id','track','NMSE','artifact_reduction','success']];bb=q[q.method==b][['cache_id','NMSE','artifact_reduction']]
                paired=aa.merge(bb,on='cache_id',suffixes=('_a','_b'),validate='one_to_one');n_total=len(paired);v=paired.dropna(subset=['NMSE_a','NMSE_b']).copy();n=len(v)
                rec={'partition':part,'kind':kind,'method':a,'baseline':b,'total_degraded_cases':n_total,'paired_available':n,'coverage':n/max(n_total,1),'method_success_all':float(aa.success.eq(True).mean()) if len(aa) else np.nan}
                if n:
                    v['delta']=v.NMSE_a-v.NMSE_b;v['harm10']=v.NMSE_a>1.1*v.NMSE_b+1e-12;v['artifact_delta']=v.artifact_reduction_a-v.artifact_reduction_b
                    tracks=v.groupby('track').delta.mean().to_numpy();ci=[np.nan,np.nan]
                    if len(tracks)>=2:ci=np.quantile(tracks[rng.integers(0,len(tracks),(2000,len(tracks)))].mean(1),[.025,.975]).tolist()
                    rec.update(track_count=len(tracks),mean_nmse_a=float(v.NMSE_a.mean()),mean_nmse_b=float(v.NMSE_b.mean()),mean_case_delta=float(v.delta.mean()),track_macro_delta=float(tracks.mean()),track_bootstrap_ci_lo=ci[0],track_bootstrap_ci_hi=ci[1],nmse_reduction_pct=100*(1-v.NMSE_a.mean()/max(v.NMSE_b.mean(),1e-12)),win_rate=float((v.delta<0).mean()),harm10=float(v.harm10.mean()),artifact_reduction_delta=float(v.artifact_delta.mean()))
                out.append(rec)
    return pd.DataFrame(out)


def run_merge(config,build):
    mode=str(config['MODE']).upper();root=Path(config['INPUT_ROOT']);work=Path(config['WORK_ROOT']);out=work/f'D027_TRACE_A_{mode}_MERGED_{uuid.uuid4().hex[:8]}';out.mkdir(parents=True)
    with heartbeat('Verify five complete shards and SHA256 inventories'):
        entries=discover(root,config.get('SHARD_OVERRIDES',[]),mode);units,identity,common,hardware=verify_shards(entries,mode,build)
    df=flatten(units);atomic_csv(df,out/'case_metrics.csv');atomic_csv(summaries(df),out/'summary.csv');atomic_csv(comparisons(df),out/'paired_comparisons.csv')
    write_json(out/'run_identity.json',identity);write_json(out/'hardware_audit.json',hardware);write_json(out/'case_audit.json',[{k:v for k,v in u.items() if k!='records'} for u in units])
    val=df[(df.partition=='validation')&(df.kind!='clean')];focus=['COPY','E0_SPECIFIC','GLOBAL_WITH_COPY','GLOBAL_NO_COPY','TF_NO_INPUT','TF_WITH_INPUT','TRACE_CONSTRAINED_ORACLE','TRACE_PRIVILEGED_ORACLE'];quick=summaries(val[val.method.isin(focus)]);quick=quick[(quick.partition=='validation')&(quick.kind=='ALL')];atomic_csv(quick,out/'validation_headline.csv')
    fixed={p.name:p for p in out.iterdir() if p.is_file()};marker={'schema':SCHEMA,'status':f'MERGE_{mode}_COMPLETE','common_id':common,'cases':len(units),'rows':len(df),'shards':5,'test_used':False,'oracle_only':True,'kinds':sorted(df.kind.unique().tolist()),'files':{k:sha(v) for k,v in fixed.items()}}
    write_json(out/'TRACE_A_MERGE_COMPLETE.json',marker);fixed['TRACE_A_MERGE_COMPLETE.json']=out/'TRACE_A_MERGE_COMPLETE.json';archive=work/f'TRACE_A_{mode}_FINAL_{common[:12]}.zip';zip_atomic(archive,fixed)
    print('[TRACE A MERGE COMPLETE]',archive,'cases',len(units),'rows',len(df),flush=True);print(quick[['method','cases','available','mean_NMSE','success_degraded_all']].to_string(index=False),flush=True)
    return str(archive)
