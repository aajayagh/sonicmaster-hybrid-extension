"""C0: pinned SonicMaster baseline and codec/flow diagnostics on the frozen M19 cohort."""
import gc as garbage
import math,logging,tempfile,random,importlib.metadata as md
from pathlib import Path
import numpy as np
import pandas as pd
import torch
import soundfile as sf
from scipy import signal
from next_common import *
from common import heartbeat
from scientific_sources import SOURCES
from data_contract import load_bank

BASE=('GT','COPY44','VAE_INPUT','VAE_CLEAN','SM_GENERIC','SM_SPECIFIC')
class RepeatedIDs(logging.Filter):
    def filter(self,record):return not ('deprecated' in record.getMessage().lower() and 'ids' in record.getMessage().lower())

class Backend:
    def __init__(self,cfg,device):
        self.synthetic=cfg['MODE']=='SYNTHETIC';self.device=device;self.ns={};self.pq=None
        if self.synthetic:return
        bank=load_bank(Path(cfg['INPUT_ROOT']),cfg.get('BANK_OVERRIDE',''))
        ensure(bank.ph==ASSETS['bank'] and bank.complete['inventory_sha256']==ASSETS['bank_inventory_sha'],'Wrong ResearchBank: must use TRACE-A bank')
        out=Path(cfg['WORK_ROOT'])/'C0_preflight';out.mkdir(parents=True,exist_ok=True)
        ns=dict(__name__='c0_pinned_sm',BANK=bank.root,INV=bank.inventory,protocol=bank.protocol,PH=bank.ph,ROOT=Path(cfg['INPUT_ROOT']),OUT=out,WORK=Path(cfg['WORK_ROOT']),STUDY='TRACE_C0',MODE='FULL',SR=SR,EPS=1e-12,SEED=20261211,DEVICE=str(device),bank_file=bank.bank_file,readj=read_json,sha=sha,digest=digest,js=lambda name,obj:write_json(out/name,obj),heartbeat=heartbeat,RepeatedIDs=RepeatedIDs,tempfile=tempfile,md=md,logging=logging,Path=Path,os=os,sys=sys,json=json,hashlib=hashlib,math=math,random=random,RUN_PQ=False,RUN_FAD=bool(cfg.get('RUN_PERCEPTUAL',False)),ALLOW_HF_METADATA_LOOKUP=True,RIR_OVERRIDE='')
        torch.set_float32_matmul_precision('highest');torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
        for name in ('GPU_IMPORTS','ASSETS'):exec(compile(SOURCES[name],name+'.py','exec'),ns)
        self.ns=ns
        if cfg.get('RUN_PERCEPTUAL',False):
            from huggingface_hub import hf_hub_download
            candidates=[p for p in Path(cfg['INPUT_ROOT']).rglob('checkpoint.pt') if p.is_file() and sha(p)==ASSETS['pq_sha256']]
            self.pq=candidates[0] if candidates else Path(hf_hub_download('facebook/audiobox-aesthetics','checkpoint.pt',revision=ASSETS['pq_revision'],token=ns.get('TOKEN')))
            ensure(sha(self.pq)==ASSETS['pq_sha256'],'PQ checkpoint SHA mismatch');from audiobox_aesthetics.infer import initialize_predictor
            print('[PQ ASSET PASS]',ASSETS['pq_revision'],flush=True)
            # Validate score APIs before allocating SonicMaster and opening data.
            from transformers import ClapModel,AutoProcessor
            tone=(.08*np.sin(2*np.pi*220*np.arange(10*SR)/SR)).astype(np.float32)
            proc=AutoProcessor.from_pretrained(str(ns['CLAP_LOCAL']),local_files_only=True);net=ClapModel.from_pretrained(str(ns['CLAP_LOCAL']),local_files_only=True).to(device).eval()
            with torch.inference_mode():
                q=proc(audio=signal.resample_poly(tone,160,147),sampling_rate=48000,return_tensors='pt');v=net.get_audio_features(**{k:a.to(device) for k,a in q.items()});v=v if torch.is_tensor(v) else v.pooler_output;ensure(v.ndim==2 and torch.isfinite(v).all().item(),'CLAP API failure')
            del net,proc,q,v;garbage.collect();torch.cuda.empty_cache()
            with tempfile.TemporaryDirectory() as tmp:
                w=Path(tmp)/'canary.wav';sf.write(w,tone,SR,subtype='FLOAT');pred=initialize_predictor(str(self.pq));z=pred.forward([{'path':str(w)}])[0];ensure(all(np.isfinite(float(z[k])) for k in ('PQ','CE','PC','CU')),'PQ API failure');del pred,z
            garbage.collect();torch.cuda.empty_cache();print('[PERCEPTUAL API PASS]',flush=True)
        for name in ('MODEL_SETUP','MODEL_FUNCTIONS'):exec(compile(SOURCES[name],name+'.py','exec'),ns)
        # Real model API canary on full native geometry before reading R64.
        t=np.arange(30*SR,dtype=np.float32)/SR;x=np.stack([.08*np.sin(2*np.pi*220*t),.08*np.sin(2*np.pi*330*t)]).astype(np.float32)
        z=self.encode(x);a=self.decode(z,len(t));ensure(a.shape==x.shape and np.isfinite(a).all(),'VAE canary')
        ns['verify_parity'](z,ns['PROMPT']);
        if int(cfg['JOB_ID'])==2:
            short=x[:,10*SR:20*SR]; zs=self.encode(short); ys=self.decode(self.flow(zs,10,ns['PROMPT']),10*SR);ensure(ys.shape==short.shape and np.isfinite(ys).all(),'Short context API failure')
        print('[MODEL FUNCTIONAL PREFLIGHT PASS]',flush=True)
    @torch.no_grad()
    def encode(self,x):
        if self.synthetic:return torch.from_numpy(x.copy())[None]
        if x.shape[-1]==30*SR:return self.ns['encode_native'](x)
        return self.ns['eo'](torch.from_numpy(x.copy())[None].to(self.device),pad=True)
    @torch.no_grad()
    def decode(self,z,n):
        if self.synthetic:return z[0,:,:n].cpu().numpy().copy()
        a=self.ns['do'](z)[0].cpu().numpy().astype(np.float32)
        ensure(a.shape[-1]>=n-2048,'Unexpected codec length')
        # Native 30 s encode has 645 frames; right-edge padding is outside scored center.
        return m.fitlen(a,n)
    @torch.no_grad()
    def flow(self,z,duration,prompt,trajectory=False):
        if self.synthetic:return (z,[z]*11) if trajectory else z
        if trajectory:
            q,rec=self.ns['traced_flow'](z,prompt,steps=10);return q,[v.to(self.device) for v in self.ns['trajectory_states'](q,rec)]
        return self.ns['flow'](z,duration=duration,steps=10,prompt=prompt,native=duration==30)
    def close(self):
        # Keep local verified paths, release large inference models before perceptual evaluation.
        clap=self.ns.get('CLAP_LOCAL');self.ns.clear();garbage.collect();torch.cuda.empty_cache();return clap

def baseline_waves(be,r,g,x,gc,xc):
    n=x.shape[-1];dur=n//SR;off=(n-gc.shape[-1])//2;crop=lambda a:np.ascontiguousarray(a[:,off:off+gc.shape[-1]])
    z=be.encode(x);zg=be.encode(g);p=gen.PROMPTS[r['kind']];generic='Master this track for me, please.'
    vg=be.flow(z,dur,generic);vs=be.flow(z,dur,p)
    return {'GT':gc,'COPY44':xc,'VAE_INPUT':crop(be.decode(z,n)),'VAE_CLEAN':crop(be.decode(zg,n)),'SM_GENERIC':np.clip(crop(be.decode(vg,n)),-1,1),'SM_SPECIFIC':np.clip(crop(be.decode(vs,n)),-1,1)}

def known_inverse(r,x,p,scale):
    # Privileged parameters only; never fit against GT. FFT room inversion is approximate.
    k=r['kind'];h=p.get('headroom_gain',1.)
    if k=='volume':return (x/(10**(p['gain_dB']*scale/20)*h)).astype(np.float32)
    if k=='destereo':
        mid=x.mean(0)/h;side=(x[0]-x[1])*.5/max(.02,p['side_scale']*scale)/h;return np.stack([mid+side,mid-side]).astype(np.float32)
    if k in ('small_room','big_room','mixed_room'):
        rt=p['rt60_proxy'];rng=np.random.default_rng(r['seed']);tt=np.arange(int(SR*rt*1.3))/SR;ir=rng.normal(size=(2,len(tt)))*np.exp(-6.91*tt/rt);ir[:,:int(.008*SR)]=0;ir/=np.maximum(np.sqrt((ir*ir).sum(-1,keepdims=True)),1e-12);wet=min(.95,p['wet']*scale);ir*=wet;ir[:,0]+=1-wet;ir*=h
        from scipy.fft import next_fast_len
        n=next_fast_len(x.shape[-1]+ir.shape[-1]-1);H=np.fft.rfft(ir,n=n);Y=np.fft.rfft(x,n=n);return np.fft.irfft(Y*H.conj()/(np.abs(H)**2+1e-4),n=n)[...,:x.shape[-1]].astype(np.float32)
    return None

def diagnostics(be,r,g,x,gc,xc,p):
    n=x.shape[-1];off=(n-gc.shape[-1])//2;crop=lambda a:np.ascontiguousarray(a[:,off:off+gc.shape[-1]])
    z=be.encode(x);zg=be.encode(g);prompt=gen.PROMPTS[r['kind']];q,states=be.flow(z,n//SR,prompt,trajectory=True)
    waves={'GT':gc,'COPY44':xc,'VAE_INPUT':crop(be.decode(z,n)),'VAE_CLEAN':crop(be.decode(zg,n)),'SM_SPECIFIC':np.clip(crop(be.decode(q,n)),-1,1)}
    for i,s in enumerate(states):waves[f'FLOW_STATE_{i:02d}']=crop(be.decode(s,n))
    short=be.encode(xc);short_out=be.flow(short,xc.shape[-1]/SR,prompt);waves['SM_SHORT_CONTEXT']=np.clip(be.decode(short_out,xc.shape[-1]),-1,1)
    for scale in (1.,.8,1.2):
        y=known_inverse(r,x,p,scale)
        if y is not None:waves['KNOWN_OP_'+str(scale)]=crop(y)
    return waves

def perceptual_score(cfg,be,store,plan,clap_path):
    # Only a preregistered medium-severity cohort + clean. No score audio in remote snapshots.
    if not cfg.get('RUN_PERCEPTUAL',False):return {}
    from transformers import ClapModel,AutoProcessor
    from audiobox_aesthetics.infer import initialize_predictor
    from tempfile import TemporaryDirectory
    out=store.out;cohort=[r for r in plan if r['severity'] in (0,2)];methods=('GT','COPY44','SM_GENERIC','SM_SPECIFIC');paths=[(r['case_id'],k,out/'score_audio'/f'{r["case_id"]}__{k}.wav') for r in cohort for k in methods]
    proc=AutoProcessor.from_pretrained(str(clap_path),local_files_only=True);net=ClapModel.from_pretrained(str(clap_path),local_files_only=True).to(be.device).eval();emb=[]
    for i,(cid,k,path) in enumerate(paths):
        unit='clap_'+cid+'__'+k;v=store.get(unit)
        if v is None:
            a,s=sf.read(path,dtype='float32',always_2d=True);ensure(s==SR,'Score WAV sample rate');np.random.seed(20261211);torch.manual_seed(20261211)
            with torch.inference_mode():
                q=proc(audio=signal.resample_poly(a.mean(1),160,147),sampling_rate=48000,return_tensors='pt');v=net.get_audio_features(**{j:t.to(be.device) for j,t in q.items()});v=v if torch.is_tensor(v) else v.pooler_output;v=v.detach().cpu().numpy()[0].tolist()
            ensure(np.isfinite(v).all(),'Nonfinite CLAP');store.put(unit,v)
        emb.append(dict(case_id=cid,method=k,embedding=v));store.tick()
        if i%32==0:print('[CLAP]',i+1,len(paths),flush=True)
    del net,proc;garbage.collect();torch.cuda.empty_cache();pred=initialize_predictor(str(be.pq));pq=[]
    for i,(cid,k,path) in enumerate(paths):
        unit='pq_'+cid+'__'+k;v=store.get(unit)
        if v is None:
            a=pred.forward([{'path':str(path)}])[0];v={j:float(a[j]) for j in ('PQ','CE','PC','CU')};ensure(all(np.isfinite(j) for j in v.values()),'Nonfinite PQ');store.put(unit,v)
        pq.append(dict(case_id=cid,method=k,**v));store.tick()
        if i%32==0:print('[PQ]',i+1,len(paths),flush=True)
    del pred;write_json(out/'clap_embeddings.json',emb);atomic_bytes(out/'pq.csv',pd.DataFrame(pq).to_csv(index=False).encode());return {k:out/k for k in ('clap_embeddings.json','pq.csv')}

def run(cfg):
    start=time.monotonic();d=device(cfg);job=int(cfg['JOB_ID']);ensure(job in (0,1,2),'C0 job');be=Backend(cfg,d);tracks,split=load_tracks(cfg);allplan=plan_for(cfg,split)
    if job<2:plan=[r for i,r in enumerate(allplan) if i%2==job]
    else:
        chosen=set(split['validation'][:2]);plan=[r for r in allplan if r['track'] in chosen and r['severity'] in (0,2)]
    protocol=dict(study='C0',job=job,mode=cfg['MODE'],plan_sha=digest(plan),full_plan_sha=digest(allplan),m19_ref=M19['source_report_sha256'],asset_contract=ASSETS,code=cfg['CODE_ID'],perceptual=bool(cfg.get('RUN_PERCEPTUAL',False)),versions=runtime_versions(),device=str(d),gpu=torch.cuda.get_device_name(0) if d.type=='cuda' else 'CPU')
    st=Store(cfg,f'TRACE_C0_{cfg["MODE"]}_J{job}',protocol);rows=[];methods=('GT','COPY44','SM_GENERIC','SM_SPECIFIC')
    for i,r in enumerate(plan):
        cid=r['case_id'];old=st.get(cid);score=cfg.get('RUN_PERCEPTUAL',False) and r['severity'] in (0,2);paths={k:st.out/'score_audio'/f'{cid}__{k}.wav' for k in methods};need=score and not all(p.is_file() for p in paths.values()) and not all(st.get('clap_'+cid+'__'+k) is not None and st.get('pq_'+cid+'__'+k) is not None for k in methods)
        if old is None or need:
            g,x,gc,xc,gl,xl,p,hs=case_audio(cfg,tracks,r);waves=baseline_waves(be,r,g,x,gc,xc) if job<2 else diagnostics(be,r,g,x,gc,xc,p)
            if old is None:
                one=score_rows(r,waves,gc,xc,gl,xl,hs,job);st.put(cid,one);old=one
            if need:
                for k,path in paths.items():
                    path.parent.mkdir(parents=True,exist_ok=True);tmp=path.with_suffix('.tmp');sf.write(tmp,waves[k].T,SR,format='WAV',subtype='FLOAT');os.replace(tmp,path)
        rows.extend(old);st.tick()
        print('[C0]',job,i+1,len(plan),r['kind'],flush=True)
    ensure(set(v['case_id'] for v in rows)=={v['case_id'] for v in plan},'Coverage error');clap=be.close();del tracks;garbage.collect()
    extra=perceptual_score(cfg,be,st,plan,clap);write_json(st.out/'audit.json',dict(seconds=time.monotonic()-start,synthetic_backend=be.synthetic,perceptual=bool(cfg.get('RUN_PERCEPTUAL')),test_used=False,metric='M19-proxy-v1',fullband=True,flow_steps=10,known_operator_privileged=True));extra['audit.json']=st.out/'audit.json'
    return st.finish(rows,plan,extra)
