"""Process-isolated two GPU launch; source checks, CPU merge and paired statistics."""
from pathlib import Path
import os,sys,json,time,uuid,hashlib,zipfile,io,subprocess

def preflight(cfg):
 if cfg['MODE']=='SYNTHETIC':
  import numpy,pandas,scipy,torch,soundfile
  print('[SYNTHETIC DEPENDENCY PASS]',flush=True)
 else:
  from bootstrap import dependency_preflight
  dependency_preflight('GPU',cfg)
 # AUTO enables off-session backup only when a private repository was explicitly configured.
 if cfg.get('ENABLE_HF_BACKUP')=='AUTO':
  cfg['HF_REPO']=cfg.get('HF_REPO') or os.getenv('TRACE_CHECKPOINT_REPO','')
  cfg['ENABLE_HF_BACKUP']=bool(cfg['HF_REPO'])
 if not cfg.get('ENABLE_HF_BACKUP'):
  print('[BACKUP NOTICE] Local resume ON. No verified off-session backup until a private HF dataset repo is configured.',flush=True)
 if cfg.get('ENABLE_HF_BACKUP'):
  from huggingface_hub import HfApi
  token=os.getenv('HF_CHECKPOINT_TOKEN')
  if not token:
   from kaggle_secrets import UserSecretsClient
   token=UserSecretsClient().get_secret('HF_CHECKPOINT_TOKEN')
  if not token or not cfg.get('HF_REPO'):raise RuntimeError('Set private HF dataset repo + HF_CHECKPOINT_TOKEN')
  api=HfApi(token=token);api.create_repo(repo_id=cfg['HF_REPO'],repo_type='dataset',private=True,exist_ok=True)
  if not api.repo_info(repo_id=cfg['HF_REPO'],repo_type='dataset').private:raise RuntimeError('Backup repository must be private')

def checked_report(path):
 with zipfile.ZipFile(path) as z:
  if z.testzip() is not None:raise RuntimeError('ZIP CRC failure')
  m=json.loads(z.read('NEXT_COMPLETE.json'));f={}
  if m['status']!='COMPLETE':raise RuntimeError('Incomplete report')
  for name,h in m['files'].items():
   if Path(name).name!=name:raise RuntimeError('Invalid report member')
   raw=z.read(name)
   if hashlib.sha256(raw).hexdigest()!=h:raise RuntimeError('Report SHA mismatch '+name)
   f[name]=raw
 return m,f

def gpu_query():
 try:return subprocess.check_output(['nvidia-smi','--query-gpu=index,uuid,name,utilization.gpu,memory.used,memory.total','--format=csv,noheader,nounits'],text=True,timeout=5).strip().splitlines()
 except Exception:return []

def restore_bundle(cfg,control):
 """Accept explicit merged ZIP/extracted tree or unique attached matching snapshots ZIP.
 The worker validates all member hashes and full protocol before restoring.
 """
 from common import read_json,atomic_bytes
 from store import ensure
 explicit=cfg.get('RESTORE_BUNDLE','')
 if not explicit and not cfg.get('RESTORE_GPU0') and not cfg.get('RESTORE_GPU1') and cfg['MODE']!='SYNTHETIC' and not list(Path(cfg['WORK_ROOT']).glob('TRACE_K3_PILOT_J*/run_identity.json')):
  roots=list(Path(cfg['INPUT_ROOT']).rglob('TRACE_K3_PILOT_MERGED_*_snapshots.zip'))
  if not roots:
   roots=[p.parent for p in Path(cfg['INPUT_ROOT']).rglob('K3_SNAPSHOT_BUNDLE.json')]
  ensure(len(roots)<=1,'Ambiguous K3 recovery bundles; set RESTORE_BUNDLE explicitly')
  if roots:explicit=str(roots[0])
 if not explicit:return
 ensure(not cfg.get('RESTORE_GPU0') and not cfg.get('RESTORE_GPU1'),'Choose bundle OR per-worker restores')
 path=Path(explicit);found={}
 if path.is_file():
  with zipfile.ZipFile(path) as z:
   man=json.loads(z.read('K3_SNAPSHOT_BUNDLE.json'));ensure(man['schema']=='TRACE-K3-v1' and man['mode']==cfg['MODE'] and man['code']==cfg['CODE_ID'],'Bundle protocol mismatch')
   for i in (0,1):
    name=f'gpu{i}_snapshot.zip';raw=z.read(name);ensure(hashlib.sha256(raw).hexdigest()==man['files'][name],'Bundle SHA mismatch');p=control/name;atomic_bytes(p,raw);found[i]=str(p)
 elif path.is_dir():
  for i in (0,1):
   q=list(path.rglob(f'gpu{i}_snapshot.zip'));ensure(len(q)<=1,'Ambiguous worker ZIP')
   if q:found[i]=str(q[0])
  for m in path.rglob('snapshot_manifest.json'):
   ident=read_json(m.parent/'run_identity.json');p=ident['protocol']
   if p.get('schema')=='TRACE-K3-v1' and p.get('code')==cfg['CODE_ID'] and p.get('mode')==cfg['MODE']:
    i=int(p['job']);ensure(i not in found,'Ambiguous extracted worker snapshot');found[i]=str(m.parent)
 else:raise RuntimeError('Recovery bundle not found '+str(path))
 ensure(set(found)=={0,1},'Expected two worker snapshots')
 for i in (0,1):cfg[f'RESTORE_GPU{i}']=found[i]
 print('[RESTORE BUNDLE]',found,flush=True)

def merge(cfg,results,telemetry):
 import numpy as np,pandas as pd
 from common import digest,sha,write_json,atomic_csv
 from store import ensure
 import k3,trace_b2 as b
 here=Path(__file__).parent;dfs=[];ids=[];plans=[];audits=[]
 for q in results:
  m,f=checked_report(q['report']);ident=json.loads(f['run_identity.json']);pr=ident['protocol'];audit=json.loads(f['audit.json']);plan=json.loads(f['plan.json']);d=pd.read_csv(io.BytesIO(f['case_metrics.csv']));ensure(digest(ident)==q['identity']==m['identity'] and digest(pr)==m['protocol_id'],'Worker identity mismatch');ensure(pr['schema']==k3.SCHEMA and pr['job']==q['slot'] and pr['mode']==cfg['MODE'] and pr['code']==cfg['CODE_ID'] and pr['plan_sha']==digest(plan),'Worker protocol mismatch');ensure(m['cases']==len(plan) and m['rows']==len(d) and len(d)==len(plan)*len(k3.METHODS) and not d.duplicated(['case_id','method']).any(),'Worker coverage mismatch');expected={(r['unit_id'],n) for r in plan for n in k3.METHODS};ensure(set(map(tuple,d[['case_id','method']].itertuples(index=False,name=None)))==expected,'Case-method mismatch');ensure(d.groupby('case_id').input_sha.nunique().max()==1 and d.groupby('case_id').gt_sha.nunique().max()==1,'Within-unit hash mismatch');ensure(np.isfinite(d[['nmse','ambiguous_nmse','observed_nmse','measurement_nmse','ambiguous_reference_energy','unit_seconds']].to_numpy(float)).all(),'Nonfinite metric');ensure(bool(audit['backend']['synthetic_backend'])==(cfg['MODE']=='SYNTHETIC'),'Synthetic/real mismatch');ensure(audit['flow_calls_this_attempt']==2*audit['new_units'],'Flow count mismatch');dfs.append(d);ids.append(ident);plans.extend(plan);audits.append(audit)
 ensure(len(ids)==2 and {a['protocol']['job'] for a in ids}=={0,1},'Two slots required')
 for key in ('data_sha','full_plan_sha','assets','methods','prompts','generic','steps','solver','guidance','seed'):
  ensure(ids[0]['protocol'][key]==ids[1]['protocol'][key],'Worker mismatch '+key)
 d=pd.concat(dfs,ignore_index=True);ensure(not d.duplicated(['case_id','method']).any(),'Duplicate merged coverage');ensure(len(set(r['unit_id'] for r in plans))==len(plans),'Duplicate plan unit')
 if cfg['MODE']=='PILOT':ensure(len(plans)==288 and len(d)==5472,'Full pilot count mismatch')
 else:ensure(len(plans)==16 and len(d)==304,'Synthetic count mismatch')
 # Reassemble original order to validate the committed full evaluation plan.
 if cfg['MODE']=='PILOT':
  full=[]
  for r in json.loads((here/'frozen_panel.json').read_text()):
   full.append(dict(r,context='SHORT',unit_id=r['case_id']+'__SHORT'))
   if r['kind'] in k3.LONG_KINDS:full.append(dict(r,context='NATIVE30',unit_id=r['case_id']+'__NATIVE30'))
  ensure(digest(full)==ids[0]['protocol']['full_plan_sha'] and {r['unit_id']:r for r in plans}=={r['unit_id']:r for r in full},'Full frozen plan mismatch');plans=full
 copies=d[d.method=='COPY'];short=copies[copies.context=='SHORT'];long=copies[copies.context=='NATIVE30'];j=long.merge(short,on='physical_case_id',suffixes=('_long','_short'),validate='one_to_one');ensure(len(j)==len(long) and j.gt_sha_long.equals(j.gt_sha_short) and j.input_sha_long.equals(j.input_sha_short),'Context scored hash mismatch');ensure(np.max(np.abs(j.nmse_long-j.nmse_short))<1e-7,'Context COPY parity')
 history=[];hist_audit={}
 if cfg['MODE']=='PILOT':
  for stage in ('k01','k2','c1r'):
   h=pd.read_csv(here/(stage+'_history.csv'));h['source_study']=stage.upper();h=h.rename(columns={'case_id':'physical_case_id'});k=short[['physical_case_id','input_sha','gt_sha','nmse','ambiguous_reference_energy']].merge(h[h.method=='COPY'],on='physical_case_id',suffixes=('_new','_old'),validate='one_to_many');ensure(k.physical_case_id.nunique()==240 and k.input_sha_new.equals(k.input_sha_old) and k.gt_sha_new.equals(k.gt_sha_old),'Historical COPY hash mismatch '+stage);delta=float(np.max(np.abs(k.nmse_new-k.nmse_old)));ensure(delta<2e-5,'Historical COPY NMSE mismatch '+stage);chk=h.merge(short[['physical_case_id','input_sha','gt_sha','track','kind']],on='physical_case_id',suffixes=('','_check'),validate='many_to_one');ensure(chk.input_sha.equals(chk.input_sha_check) and chk.gt_sha.equals(chk.gt_sha_check),'Historical all-row parity '+stage);h['track']=chk.track_check if 'track_check' in chk else chk.track;h['kind']=chk.kind_check if 'kind_check' in chk else chk.kind;history.append(h);hist_audit[stage]=dict(rows=len(h),cases=240,all_input_and_gt_hashes_equal=True,max_copy_nmse_delta=delta)
 # All metrics derived from the same un-clipped float32 output; no per-case method selection.
 d['group']=np.where(d.kind.str.contains('clip'),'clipping',np.where(d.kind.isin(['mono','side_band']),'stereo_or_joint',np.where(d.kind.isin(['bandlimit','bandlimit_severe','gain_band','delay_band']),'bandwidth','other')))
 deg=d[d.kind!='identity'];amb=deg[deg.ambiguous_reference_energy>1e-8];nums=['nmse','ambiguous_nmse','observed_nmse','measurement_nmse','side_nmse','hf_nmse','phase_cos_error','nmse_to_input','harm10','clip_fraction']
 root=Path(cfg['WORK_ROOT'])/f'TRACE_K3_{cfg["MODE"]}_MERGED_{digest(ids)[:12]}';root.mkdir(parents=True,exist_ok=True);atomic_csv(d,root/'case_metrics.csv');write_json(root/'plan.json',plans)
 def summary(x,keys,path):atomic_csv(x.groupby(keys)[nums].agg('mean').reset_index().merge(x.groupby(keys).size().rename('cases').reset_index(),on=keys),root/path)
 summary(deg,['context','method'],'degraded_summary.csv');summary(amb,['context','method'],'ambiguous_summary.csv');summary(amb,['context','group','method'],'ambiguous_by_group.csv');summary(deg,['context','kind','method'],'by_kind.csv');summary(d[d.kind=='identity'],['context','method'],'clean_summary.csv')
 if history:atomic_csv(pd.concat(history,ignore_index=True),root/'historical_metrics.csv')
 # Track-cluster bootstrap (case-weighted ratio, preserve all cases per sampled track).
 comparisons=[]
 def paired(new,ref,metric,ctx,subset,group,new_name,ref_name):
  left=new[['physical_case_id','track',metric]].rename(columns={metric:'new'});right=ref[['physical_case_id',metric]].rename(columns={metric:'ref'});j=left.merge(right,on='physical_case_id',validate='one_to_one');ensure(len(j)==len(left),'Paired comparison missing cases')
  if j.empty:return
  t=j.groupby('track').agg(new=('new','sum'),ref=('ref','sum'),n=('new','size'));arr=t.to_numpy(float);rng=np.random.default_rng(20261215);ii=rng.integers(0,len(t),(10000,len(t)));z=arr[ii].sum(1);delta=(z[:,0]-z[:,1])/z[:,2];ci=np.quantile(delta,[.025,.975]);v1=float(j.new.mean());v0=float(j.ref.mean());comparisons.append(dict(context=ctx,subset=subset,group=group,metric=metric,new=new_name,ref=ref_name,cases=len(j),tracks=len(t),mean_new=v1,mean_ref=v0,relative_gain=None if v0<=1e-12 else 1-v1/v0,delta=v1-v0,ci95_low=float(ci[0]),ci95_high=float(ci[1])))
 for ctx in ('SHORT','NATIVE30'):
  for subset,x in [('degraded',deg),('ambiguous',amb),('nonclipping_ambiguous',amb[amb.group!='clipping'])]:
   xx=x[x.context==ctx];metric='nmse' if subset=='degraded' else 'ambiguous_nmse'
   for group in ['all']+(['clipping','stereo_or_joint','bandwidth'] if subset=='ambiguous' else []):
    a=xx if group=='all' else xx[xx.group==group]
    for prompt in ('SM_GENERIC','SM_TASK'):
     for new,ref in [(prompt,'COPY'),(prompt,'NATIVE'),(prompt+'_WRP','COPY'),(prompt+'_PROJECTED','COPY_PROJECTED'),(prompt+'_PROJECTED','NATIVE_PROJECTED'),(prompt+'_WRP_PROJECTED','COPY_PROJECTED'),(prompt+'_WRP_PROJECTED','NATIVE_PROJECTED'),(prompt+'_WRP_WRONG_GAIN','COPY_WRONG_GAIN'),(prompt+'_WRONG_GAIN','NATIVE_WRONG_GAIN')]:
      paired(a[a.method==new],a[a.method==ref],metric,ctx,subset,group,new,ref)
     if history and ctx=='SHORT':
      for stage,h in zip(('K01','K2','C1R'),history):
       refs=[('KVAE','NATIVE_INPUT_PROJECTED'),('OOBLECK','NATIVE_INPUT_PROJECTED')] if stage=='K01' else [('KVAE','DIRECT_PROJECTED'),('KVAE','DIRECT_WRP_PROJECTED'),('KVAE','FLOW8_WRP_PROJECTED'),('OOBLECK','DIRECT_PROJECTED')] if stage=='K2' else []
       for codec,ref in refs:
        z=h[(h.codec==codec)&(h.method==ref)];paired(a[a.method==prompt+'_PROJECTED'],z,metric,ctx,subset,group,prompt+'_PROJECTED',stage+'_'+codec+'_'+ref)
 # Short/native30 matched context comparison, only the fixed 48 cases.
 for method in ('NATIVE','NATIVE_PROJECTED','SM_GENERIC','SM_GENERIC_PROJECTED','SM_GENERIC_WRP_PROJECTED','SM_TASK','SM_TASK_PROJECTED','SM_TASK_WRP_PROJECTED'):
  for subset,x,metric in [('degraded',deg,'nmse'),('ambiguous',amb,'ambiguous_nmse')]:
   a=x[(x.context=='NATIVE30')&(x.method==method)];b0=x[(x.context=='SHORT')&(x.method==method)];paired(a,b0,metric,'NATIVE30_vs_SHORT',subset,'all',method+'_NATIVE30',method+'_SHORT')
 comp=pd.DataFrame(comparisons);atomic_csv(comp,root/'paired_bootstrap.csv')
 # Primary pre-specified screen: generic prompt; exact projection, 4s matched; no task-specific selection.
 screen={}
 for ref in ('COPY_PROJECTED','NATIVE_PROJECTED','K2_KVAE_DIRECT_PROJECTED'):
  for subset in ('ambiguous','nonclipping_ambiguous'):
   q=comp[(comp.context=='SHORT')&(comp.subset==subset)&(comp.group=='all')&(comp.new=='SM_GENERIC_PROJECTED')&(comp.ref==ref)];
   if len(q):
    r=q.iloc[0];screen[subset+'__'+ref]=dict(cases=int(r.cases),tracks=int(r.tracks),relative_gain=float(r.relative_gain) if pd.notna(r.relative_gain) else None,ci95_low=float(r.ci95_low),ci95_high=float(r.ci95_high),pass_5pct_and_ci=bool(pd.notna(r.relative_gain) and r.relative_gain>=.05 and r.ci95_high<0))
 write_json(root/'SCREEN.json',screen);write_json(root/'history_provenance.json',json.loads((here/'history_provenance.json').read_text()) if history else {});write_json(root/'merge_audit.json',dict(schema=k3.SCHEMA,mode=cfg['MODE'],worker_ids=ids,workers=audits,telemetry=telemetry,remote=[q['remote'] for q in results],history=hist_audit,test_used=False,projection_privileged=True,task_prompt_privileged=True,unclipped=True,train_updates=0,perceptual=False,primary='SHORT SM_GENERIC_PROJECTED vs physical/native/K2 baselines; ambiguous/nonclipping; single checkpoint pilot'))
 fs={p.name:p for p in root.iterdir() if p.is_file() and p.name not in ('K3_COMPLETE.json','K3_SNAPSHOT_BUNDLE.json')};write_json(root/'K3_COMPLETE.json',dict(schema=k3.SCHEMA,status='COMPLETE',mode=cfg['MODE'],code=cfg['CODE_ID'],cases_contexts=len(plans),unique_physical_cases=d.physical_case_id.nunique(),rows=len(d),files={n:sha(p) for n,p in fs.items()}));fs['K3_COMPLETE.json']=root/'K3_COMPLETE.json';dest=root.with_name(root.name+'_reports.zip');b.zip_atomic(dest,fs)
 snaps={f'gpu{q["slot"]}_snapshot.zip':Path(q['snapshot']) for q in results};write_json(root/'K3_SNAPSHOT_BUNDLE.json',dict(schema=k3.SCHEMA,mode=cfg['MODE'],code=cfg['CODE_ID'],files={n:sha(p) for n,p in snaps.items()}));snaps['K3_SNAPSHOT_BUNDLE.json']=root/'K3_SNAPSHOT_BUNDLE.json';b.zip_atomic(root.with_name(root.name+'_snapshots.zip'),snaps)
 print('[SCREEN]',json.dumps(screen,indent=2),flush=True);print('[COMPLETE]',dest,flush=True);return dest

def main(cfg):
 preflight(cfg)
 import torch
 from common import digest,write_json,read_json
 from store import ensure
 synth=cfg['MODE']=='SYNTHETIC';ensure(cfg['MODE'] in ('SYNTHETIC','PILOT'),'Unsupported mode');work=Path(cfg['WORK_ROOT']);work.mkdir(parents=True,exist_ok=True)
 if synth:devices=['','']
 else:
  n=torch.cuda.device_count();ensure(n>=2,'K3 requires two GPUs: select T4 x2. No silent single-GPU execution');visible=os.getenv('CUDA_VISIBLE_DEVICES','');tokens=visible.split(',') if visible else [str(i) for i in range(n)];ensure(len(tokens)>=2 and tokens[0]!=tokens[1],'GPU isolation unavailable');devices=tokens[:2]
 control=work/'telemetry'/cfg['CODE_ID'][:12]/uuid.uuid4().hex;control.mkdir(parents=True);cfg['CONTROL_DIR']=str(control);restore_bundle(cfg,control);path=control/'config.json';write_json(path,cfg);runtime=Path(__file__).parent;start=time.monotonic();processes=[];offsets={};samples=[]
 def save(status):write_json(control/'telemetry.json',dict(status=status,mode=cfg['MODE'],physical_devices=devices,parallel_workers=True,wall_seconds=time.monotonic()-start,samples=samples,allocated_gpu_seconds_estimate=None if synth else 2*(time.monotonic()-start)))
 print('[GPU PLAN]',devices,'two parallel workers',flush=True)
 try:
  for i in (0,1):
   env=dict(os.environ,CUDA_VISIBLE_DEVICES=devices[i],OMP_NUM_THREADS=str(cfg['CPU_THREADS']),OPENBLAS_NUM_THREADS=str(cfg['CPU_THREADS']),MKL_NUM_THREADS=str(cfg['CPU_THREADS']),TOKENIZERS_PARALLELISM='false',PYTHONUNBUFFERED='1');log=control/f'worker_{i}.log'
   with log.open('w') as f:proc=subprocess.Popen([sys.executable,'-u',str(runtime/'k3.py'),str(path),str(i)],env=env,cwd=runtime,stdout=f,stderr=subprocess.STDOUT)
   processes.append((i,proc,log));offsets[i]=0
  while True:
   for i,proc,log in processes:
    with log.open() as f:f.seek(offsets[i]);tail=f.read();offsets[i]=f.tell()
    if tail:print(f'[WORKER {i}] '+tail,end='',flush=True)
   states=[p.poll() for _,p,_ in processes]
   if not synth:samples.append(dict(elapsed_sec=time.monotonic()-start,nvidia_smi=gpu_query(),worker_status=states))
   save('RUNNING');ensure(not any(v not in (0,None) for v in states),'Worker failed; inspect logs '+str([(i,p.poll(),str(l)) for i,p,l in processes]));
   if all(v==0 for v in states):break
   time.sleep(.5 if synth else 5)
 except BaseException:
  for _,p,_ in processes:
   if p.poll() is None:p.terminate()
  for _,p,_ in processes:
   try:p.wait(timeout=10)
   except subprocess.TimeoutExpired:p.kill()
  save('INTERRUPTED');raise
 save('COMPLETE');attempts=[read_json(p) for p in sorted(control.parent.glob('*/telemetry.json'))];telemetry=dict(attempts=attempts,wall_seconds_local_sum=sum(a['wall_seconds'] for a in attempts),note='Local attempt history survives local resume. Completed-unit seconds survive snapshot restore; parent GPU samples from lost sessions cannot be reconstructed. Not Kaggle quota accounting.');merge(cfg,[read_json(control/f'worker_{i}_result.json') for i in (0,1)],telemetry)
if __name__=='__main__':main(json.loads(Path(sys.argv[1]).read_text()))
