"""TRACE-K3: pretrained SonicMaster null/ambiguous-information audit. No training.
Restricted noiseless C1R operators; labelled prompts and projection are privileged.
"""
import os,sys,time,math,random,logging,tempfile,hashlib,json,importlib.metadata as md
from pathlib import Path
import numpy as np,pandas as pd,torch
from torch.nn import functional as F
from common import digest,sha,write_json,read_json,atomic_bytes,atomic_csv,heartbeat,runtime_versions
from store import Store,ensure
import study as s,physics as p,trace_b2 as b
HERE=Path(__file__).resolve().parent
SCHEMA='TRACE-K3-v1';GENERIC='Master this track for me, please.'
LONG_KINDS=('identity','mono','bandlimit_severe','clip_severe')
PROMPTS={
 'identity':'Preserve the original sound without changing the track.',
 'gain_atten':'Restore the original loudness of this track.', 'gain_boost':'Restore the original loudness of this track.', 'gain_severe':'Restore the original loudness of this track.',
 'eq_tilt':'Restore natural frequency balance.', 'eq_severe':'Restore natural frequency balance.',
 'narrow':'Restore the original stereo width.', 'mono':'Restore the original stereo image.', 'swap':'Restore the original left and right stereo channel arrangement.',
 'delay':'Restore the original temporal alignment.', 'delay_param':'Restore the original temporal alignment.',
 'bandlimit':'Restore missing frequency content and natural frequency balance.', 'bandlimit_severe':'Restore missing frequency content and natural frequency balance.',
 'gain_band':'Restore missing frequency content and original loudness.', 'side_band':'Restore missing frequency content and stereo image.', 'delay_band':'Restore missing frequency content and original temporal alignment.',
 'clip':'Remove clipping and restore the original waveform.', 'clip_severe':'Remove clipping and restore the original waveform.',
 'gain_then_clip':'Remove clipping and restore original loudness.', 'clip_then_gain':'Remove clipping and restore original loudness.'}
BASE=('COPY','KNOWN_MINNORM','COPY_PROJECTED','COPY_WRONG_GAIN','NATIVE','NATIVE_PROJECTED','NATIVE_WRONG_GAIN')
SUFFIX=('','_WRP','_PROJECTED','_WRP_PROJECTED','_WRONG_GAIN','_WRP_WRONG_GAIN')
METHODS=BASE+tuple(m+x for m in ('SM_GENERIC','SM_TASK') for x in SUFFIX)
assert len(METHODS)==19
class RepeatedIDs(logging.Filter):
 def filter(self,record):return not ('deprecated' in record.getMessage().lower() and 'ids' in record.getMessage().lower())
class Backend:
 def __init__(self,cfg,dev,sr,slot):
  self.dev=dev;self.sr=sr;self.synth=cfg['MODE']=='SYNTHETIC';self.ns={};self.audit={};self.calls=0
  if self.synth:
   self.audit={'synthetic_backend':True,'purpose':'plumbing QA only'};return
  from scientific_sources import SOURCES
  from data_contract import load_bank
  ac=read_json(HERE/'asset_contract.json');bank=load_bank(Path(cfg['INPUT_ROOT']),cfg.get('BANK_OVERRIDE',''))
  ensure(bank.ph==ac['bank'] and bank.complete['inventory_sha256']==ac['bank_inventory_sha'],'Wrong ResearchBank')
  out=Path(cfg['CONTROL_DIR'])/f'assets_gpu{slot}';out.mkdir(parents=True,exist_ok=True)
  ns=dict(__name__='k3_pinned_sm',BANK=bank.root,INV=bank.inventory,protocol=bank.protocol,PH=bank.ph,ROOT=Path(cfg['INPUT_ROOT']),OUT=out,WORK=Path(cfg['WORK_ROOT']),STUDY='TRACE_K3',MODE='FULL',SR=sr,EPS=1e-12,SEED=20261211,DEVICE=str(dev),bank_file=bank.bank_file,readj=read_json,sha=sha,digest=digest,js=lambda name,obj:write_json(out/name,obj),heartbeat=heartbeat,RepeatedIDs=RepeatedIDs,tempfile=tempfile,md=md,logging=logging,Path=Path,os=os,sys=sys,json=json,hashlib=hashlib,math=math,random=random,RUN_PQ=False,RUN_FAD=False,ALLOW_HF_METADATA_LOOKUP=True,RIR_OVERRIDE='')
  torch.set_float32_matmul_precision('highest');torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
  for name in ('GPU_IMPORTS','ASSETS'):exec(compile(SOURCES[name],name+'.py','exec'),ns)
  # Verify historical codec SHA exactly, not just the repository name.
  expected=read_json(HERE/'history_provenance.json')['K2']['assets']['OOBLECK'];ensure(bank.protocol['o_revision']==expected['revision'],'Oobleck revision differs from K2')
  for name,h in expected['sha256'].items():ensure(sha(Path(ns['O_LOCAL'])/name)==h,'Oobleck SHA differs from K2 '+name)
  for name in ('MODEL_SETUP','MODEL_FUNCTIONS'):exec(compile(SOURCES[name],name+'.py','exec'),ns)
  self.ns=ns
  # Native upstream hook/Euler parity from C0; independent short API canary.
  t=np.arange(30*sr,dtype=np.float32)/sr;x=np.stack([.08*np.sin(2*np.pi*220*t),.08*np.sin(2*np.pi*330*t)]).astype(np.float32)
  z=self.encode(x,30);ns['verify_parity'](z,GENERIC)
  short=x[:,:4*sr].copy();n=self.encode(short,4);a=self.decode(n,4*sr);v=self.decode(self.flow(n,4,GENERIC),4*sr);ensure(a.shape==v.shape==short.shape and np.isfinite(v).all(),'4-second API canary')
  self.audit=dict(synthetic_backend=False,assets=read_json(out/'ModelAssetAudit.json'),weights=read_json(out/'weights_audit.json'),parity=read_json(out/'hook_parity.json'),oobleck_sha=expected['sha256'],short_canary_shape=list(n.shape),bank=bank.ph,sm_commit=bank.protocol['sm_commit'],sm_revision=bank.protocol['sm_revision'],t5_revision=ns['T5_REV']);self.calls=0
  print('[MODEL API PASS]',slot,flush=True)
 @torch.no_grad()
 def encode(self,x,dur):
  if self.synth:
   t=torch.from_numpy(x.copy())[None];return F.avg_pool1d(t,8,8)
  if dur==30:return self.ns['encode_native'](x)
  return self.ns['eo'](torch.from_numpy(x.copy())[None].to(self.dev),pad=True)
 @torch.no_grad()
 def decode(self,z,n):
  if self.synth:return F.interpolate(z,size=n,mode='linear',align_corners=False)[0].numpy().copy()
  a=self.ns['do'](z)[0].detach().cpu().float().numpy();ensure(a.shape[0]==2 and a.shape[-1]>=n-2048 and np.isfinite(a).all(),'Decoder shape/finite')
  # 30s native geometry is slightly shorter than input; no scored padding is allowed.
  return a[:,:n].copy()
 @torch.no_grad()
 def flow(self,z,dur,prompt):
  self.calls+=1
  if self.synth:return z*.93+(0.025 if prompt!=GENERIC else .01)*torch.roll(z,1,-1)
  return self.ns['flow'](z.clone(),duration=dur,steps=10,prompt=prompt,native=dur==30)

def plan_for(split,sr,synth):
 panel=s.panel(split,synth,sr);out=[]
 if not synth:ensure(panel==read_json(HERE/'frozen_panel.json'),'C1R panel differs from K2 plan')
 for r in panel:
  out.append(dict(r,context='SHORT',unit_id=r['case_id']+'__SHORT'))
  if synth or r['kind'] in LONG_KINDS:out.append(dict(r,context='NATIVE30',unit_id=r['case_id']+'__NATIVE30'))
 return out

def pair(tracks,r,sr,synth):
 g,y,c=s.panel_pair(tracks,r,sr,synth)
 if r['context']=='SHORT':return g,y,c,2 if synth else 4
 if synth:
  pad=sr;g=np.pad(g,((0,0),(pad,pad)),mode='reflect');y=np.pad(y,((0,0),(pad,pad)),mode='reflect');return np.ascontiguousarray(g),np.ascontiguousarray(y),slice(pad+c.start,pad+c.stop),4
 # Center exactly the original 4s context inside a native 30s observation. No GT is given to inference.
 pad=13*sr;start=r['start']-sr-pad;end=r['start']+3*sr+pad;track=tracks[r['track']];left=np.ascontiguousarray(track[:,start:start+pad]);right=np.ascontiguousarray(track[:,end-pad:end]);ensure(left.shape==right.shape==(2,pad),'Native context out of track bounds')
 forward=lambda a:p.forward(torch.from_numpy(a[None]),r['spec'],sr//10,sr)[0].numpy()
 gg=np.ascontiguousarray(np.concatenate([left,g,right],axis=-1));yy=np.ascontiguousarray(np.concatenate([forward(left),y,forward(right)],axis=-1));cc=slice(pad+c.start,pad+c.stop);ensure(gg.shape==yy.shape==(2,30*sr) and np.array_equal(gg[:,cc],g[:,c]) and np.array_equal(yy[:,cc],y[:,c]),'Native context parity');return gg,yy,cc,30

def eval_unit(be,r,tracks,sr,synth):
 g,y,cut,dur=pair(tracks,r,sr,synth);gc=np.ascontiguousarray(g[:,cut]);yc=np.ascontiguousarray(y[:,cut]);z=be.encode(y,dur)
 def crop(a):
  ensure(a.shape[-1]>=cut.stop,'Decoder padding would enter scored region');return np.ascontiguousarray(a[:,cut],dtype=np.float32)
 native=crop(be.decode(z,y.shape[-1]));proj=lambda v,wrong=False:s.project(np.ascontiguousarray(v,dtype=np.float32),yc,r,sr,wrong)
 waves={'COPY':yc,'KNOWN_MINNORM':proj(np.zeros_like(yc)),'COPY_PROJECTED':proj(yc),'COPY_WRONG_GAIN':proj(yc,True),'NATIVE':native,'NATIVE_PROJECTED':proj(native),'NATIVE_WRONG_GAIN':proj(native,True)}
 for name,prompt in [('SM_GENERIC',GENERIC),('SM_TASK',PROMPTS[r['kind']])]:
  raw=crop(be.decode(be.flow(z,dur,prompt),y.shape[-1]));wrp=np.ascontiguousarray(yc+(raw-native),dtype=np.float32)
  waves.update({name:raw,name+'_WRP':wrp,name+'_PROJECTED':proj(raw),name+'_WRP_PROJECTED':proj(wrp),name+'_WRONG_GAIN':proj(raw,True),name+'_WRP_WRONG_GAIN':proj(wrp,True)})
 ensure(tuple(waves)==METHODS,'Method coverage drift')
 rows=[]
 for name,v in waves.items():
  q=s.record(r,'C1R',name,v,gc,yc,sr,'SONICMASTER');q.update(case_id=r['unit_id'],physical_case_id=r['case_id'],context=r['context'],prompt_condition='generic' if name.startswith('SM_GENERIC') else 'task_informed' if name.startswith('SM_TASK') else 'none',privileged_projection=('PROJECTED' in name or 'WRONG_GAIN' in name or name=='KNOWN_MINNORM'),clip_fraction=float((np.abs(v)>1.).mean()));rows.append(q)
 return rows

def hist_copy():
 d=pd.read_csv(HERE/'k2_history.csv');q=d[(d.codec=='KVAE')&(d.method=='COPY')].set_index('case_id',verify_integrity=True);ensure(len(q)==240,'Embedded history coverage');return q

def worker(cfg,slot):
 synth=cfg['MODE']=='SYNTHETIC';sr=8000 if synth else 44100;torch.set_num_threads(cfg['CPU_THREADS']);dev=torch.device('cpu' if synth else 'cuda:0');ensure(synth or torch.cuda.device_count()==1,'Worker must see exactly one isolated GPU')
 started=time.monotonic();be=Backend(cfg,dev,sr,slot);tracks,split,data_sha=s.data(cfg,sr,False);full=plan_for(split,sr,synth);keys=split['validation'][:2] if synth else split['validation'];chosen=set(keys[slot::2]);plan=[r for r in full if r['track'] in chosen];ensure(plan,'Empty worker')
 # Fail on any mismatched scored waveform BEFORE the expensive panel inference.
 if not synth:
  hist=hist_copy()
  for r in plan:
   if r['context']!='SHORT':continue
   g,y,c=s.panel_pair(tracks,r,sr,synth);h=hist.loc[r['case_id']];ensure(s.ah(g[:,c])==h.gt_sha and s.ah(y[:,c])==h.input_sha,'K2 waveform identity mismatch '+r['case_id'])
  print('[K2 WAVEFORM PARITY PASS]',slot,len(chosen)*20,flush=True)
 protocol=dict(schema=SCHEMA,job=slot,mode=cfg['MODE'],code=cfg['CODE_ID'],data_sha=data_sha,full_plan_sha=digest(full),plan_sha=digest(plan),sr=sr,versions=runtime_versions(),device=torch.cuda.get_device_name(0) if not synth else 'CPU',assets=be.audit,methods=list(METHODS),prompts=PROMPTS,generic=GENERIC,steps=10,solver='Euler',guidance=1.,seed=0,raw_no_clamp=True,projection='privileged_C1R',history=read_json(HERE/'history_provenance.json') if not synth else {})
 # Nonsemantic measured floating-point canary values are not part of resume identity. Asset paths/diagnostic values may change across sessions.
 protocol['assets']={k:v for k,v in be.audit.items() if k not in ('parity','weights','short_canary_shape')}
 wc=dict(cfg,RESTORE_SNAPSHOT=cfg.get(f'RESTORE_GPU{slot}',''))
 st=Store(wc,f'TRACE_K3_{cfg["MODE"]}_J{slot}',protocol);rows=[];new=0
 for i,r in enumerate(plan):
  key=f'unit_{i:04d}';saved=st.get(key)
  if saved is None:
   tic=time.monotonic();saved=eval_unit(be,r,tracks,sr,synth)
   if not synth:torch.cuda.synchronize()
   dt=time.monotonic()-tic
   for row in saved:row['unit_seconds']=dt
   st.put(key,saved);new+=1;st.tick()
  ensure({v['method'] for v in saved}==set(METHODS) and all(v['case_id']==r['unit_id'] for v in saved),'Resume unit coverage mismatch');rows.extend(saved)
  if (i+1)%4==0 or i+1==len(plan):print('[K3]',slot,i+1,len(plan),r['kind'],r['context'],'new',new,flush=True)
 audit=dict(backend=be.audit,slot=slot,device_visible=os.environ.get('CUDA_VISIBLE_DEVICES',''),mode=cfg['MODE'],cases=len(plan),new_units=new,seconds_this_attempt=time.monotonic()-started,completed_unit_seconds=sum(v['unit_seconds'] for v in rows if v['method']=='COPY'),flow_calls_this_attempt=be.calls,flow_calls_expected_total=2*len(plan),test_used=False,projection_privileged=True,peak_vram_allocated_bytes=0 if synth else torch.cuda.max_memory_allocated(),peak_vram_reserved_bytes=0 if synth else torch.cuda.max_memory_reserved())
 write_json(st.out/'audit.json',audit);dest=st.finish(rows,plan,{'audit.json':st.out/'audit.json'});remote={'status':'NOT_CONFIGURED'}
 # If remote backup is explicitly enabled, ensure the final snapshot is actually uploaded and read back.
 if st.enabled:
  import subprocess
  if st.proc is not None:
   try:st.proc.wait(timeout=600)
   except subprocess.TimeoutExpired:st.proc.terminate();st.proc.wait(timeout=15)
  marker=st.latest.with_suffix('.remote.json')
  if not marker.is_file() or read_json(marker).get('status')!='VERIFIED':
   env=dict(os.environ,TRACE_NEXT_TOKEN=st.token);subprocess.run([sys.executable,str(HERE/'publish_next.py'),str(st.latest),st.repo,st.id],env=env,check=True,timeout=600)
  remote=read_json(marker);ensure(remote['status']=='VERIFIED' and remote['sha256']==sha(st.latest),'Final remote backup readback failed')
 write_json(Path(cfg['CONTROL_DIR'])/f'worker_{slot}_result.json',dict(slot=slot,report=str(dest),snapshot=str(st.latest),identity=st.id,remote=remote))
if __name__=='__main__':worker(read_json(Path(sys.argv[1])),int(sys.argv[2]))
