"""Shared, extracted-first M19 contract; atomic verified local runs and optional isolated publisher."""
from pathlib import Path
import os,sys,json,hashlib,uuid,time,zipfile,shutil,subprocess,importlib,io
import numpy as np
import pandas as pd
import soundfile as sf
import torch
import torch.nn.functional as F
from scipy import signal
import trace_b2 as b
import post as m
import r64_generator as gen
from common import digest,sha,write_json,read_json,plain,atomic_bytes,runtime_versions
HERE=Path(__file__).resolve().parent
CONTRACT=read_json(HERE/'reference_contract_b2.json'); M19=read_json(HERE/'m19_contract.json'); ASSETS=read_json(HERE/'asset_contract.json')
SR=44100

def ensure(cond,msg):
    if not cond:raise RuntimeError(msg)

def device(cfg):
    torch.set_num_threads(int(cfg.get('CPU_THREADS',2)))
    d=torch.device('cpu' if cfg['MODE']=='SYNTHETIC' else 'cuda:0')
    ensure(d.type=='cpu' or torch.cuda.is_available(),'Select GPU accelerator')
    print('[DEPENDENCY PASS]',runtime_versions(),flush=True); return d

def load_tracks(cfg,fit=False):
    if cfg['MODE']=='SYNTHETIC':
        tracks,split,_=b.synthetic_data(4000);return tracks,split
    ensure(sha(HERE/'r64_generator.py')==CONTRACT['generator_sha256'],'Embedded R64 generator mismatch')
    d=m.dataset_dir(cfg,CONTRACT);meta=pd.read_csv(d/'metadata.csv').set_index('track',verify_integrity=True);split=CONTRACT['split']
    groups=[set(split[k]) for k in ('fit','calibration','validation','test_reserved')]
    ensure([len(g) for g in groups]==[30,10,12,12] and len(set.union(*groups))==64 and set(meta.index)==set.union(*groups),'Split mismatch')
    ensure(groups[0]|groups[1]==set(meta.index[meta.split=='train']) and groups[2]==set(meta.index[meta.split=='val']) and groups[3]==set(meta.index[meta.split=='test']),'Dataset split mismatch')
    keys=(split['fit'] if fit else [])+split['validation']; out={}
    for k in keys:
        p=d/'ground_truth'/f'{k}.wav';ensure(sha(p)==str(meta.loc[k,'wav_sha256']),'WAV SHA mismatch '+k)
        # Memory-map is unavailable for compressed WAV; decode only requested tracks.
        a,s=sf.read(p,dtype='float32',always_2d=True);ensure(s==SR and a.shape==(90*SR,2) and np.isfinite(a).all(),'WAV format mismatch '+k)
        out[k]=np.ascontiguousarray(a.T)
    print('[DATA PASS]',len(keys),'tracks; reserved test never read',flush=True);return out,split

def plan_for(cfg,split):
    if cfg['MODE']=='SYNTHETIC':return m.m19_plan(split['validation'],'SYNTHETIC','')
    plan=m.m19_plan(split['validation'],'FULL','');ensure(plan==M19['plan'],'Frozen M19 plan mismatch');return plan

def case_audio(cfg,tracks,r):
    if cfg['MODE']=='SYNTHETIC':
        a=m.resample(tracks[r['track']],4000,SR);duration=3;score=1
    else:a=tracks[r['track']];duration=30;score=10
    g=np.ascontiguousarray(a[:,a.shape[-1]//2-duration*SR//2:a.shape[-1]//2+duration*SR//2]);ensure(g.shape==(2,duration*SR),'Context mismatch')
    x,p=gen.degrade(g,r['kind'],r['severity'],r['seed']);off=(duration-score)*SR//2
    gc=np.ascontiguousarray(g[:,off:off+score*SR]);xc=np.ascontiguousarray(x[:,off:off+score*SR]);gl=m.resample(gc,SR,16000);xl=m.resample(xc,SR,16000)
    hashes={'input_sha':m.arrays_hash(xc),'gt_sha':m.arrays_hash(gc),'input16_sha':m.arrays_hash(xl)}
    if cfg['MODE']=='FULL':
        exp=M19['wave_hashes'][r['case_id']];ensure(hashes==exp,'M19 waveform parity mismatch '+r['case_id']+' expected='+str(exp)+' actual='+str(hashes))
    return g,x,gc,xc,gl,xl,p,hashes

def parity_canary(cfg,tracks,plan):
    if cfg['MODE']!='FULL':return
    chosen={}
    for r in plan:chosen.setdefault(r['kind'],r)
    for r in chosen.values():case_audio(cfg,tracks,r)
    print('[M19 PRE-TRAIN PARITY PASS]',len(chosen),'task representatives; all cases rechecked at evaluation',flush=True)

def quality(y,g,sr):
    # No alignment or gain compensation in waveform scores. Phase error is energy-weighted cosine distance.
    e=np.asarray(y,dtype=np.float64);a=np.asarray(g,dtype=np.float64);pow=float(np.mean(a*a));err=float(np.mean((e-a)**2));sdr=10*np.log10(max(pow,1e-12)/max(err,1e-12));scale=float((e*a).sum()/max((a*a).sum(),1e-12));tar=scale*a;si=10*np.log10(max(float(np.mean(tar*tar)),1e-12)/max(float(np.mean((e-tar)**2)),1e-12));
    f,_,Y=signal.stft(y,fs=sr,nperseg=2048,noverlap=1536,axis=-1,boundary=None,padded=False);_,_,G=signal.stft(g,fs=sr,nperseg=2048,noverlap=1536,axis=-1,boundary=None,padded=False)
    w=np.abs(G)**2;cos=np.real(Y*np.conj(G))/(np.abs(Y)*np.abs(G)+1e-12);phase=float(np.sum(w*(1-cos))/max(float(w.sum()),1e-12));side=lambda x:(x[0]-x[1])*.5;mid=lambda x:x.mean(0)
    return dict(SDR=sdr,SI_SDR=si,phase_cos_error=phase,side_NMSE=m.nmse(side(e),side(a)),mid_NMSE=m.nmse(mid(e),mid(a)),true_peak=float(np.max(np.abs(signal.resample_poly(y,4,1,axis=-1)))))

def score_rows(r,waves,gc,xc,gl,xl,hashes,job,extra=True):
    gf=m.features(gc,SR);lf=m.features(gl,16000);b44=m.nmse(xc,gc);b16=m.nmse(xl,gl);rows=[]
    for method,y in waves.items():
        ensure(y.shape==gc.shape and np.isfinite(y).all(),'Invalid waveform '+method);yl=m.fitlen(m.resample(y,SR,16000),gl.shape[-1]);a=m.metric_row(y,gc,SR,gf);v=m.metric_row(yl,gl,16000,lf);v['err_airiness']=None
        if extra:a.update(quality(y,gc,SR))
        rows.append(dict(**r,job_id=job,method=method,**hashes,copy_NMSE_44=b44,copy_NMSE_16=b16,harm10_44=(a['NMSE']>1.1*b44 if r['kind']!='clean' else None),**{k+'_44':x for k,x in a.items()},**{k+'_16':x for k,x in v.items()}))
    return rows

class Store:
    """Local auto-resume with config+code identity, UUID, manifest-hashed units; optional private HF backup.
    A remote snapshot must be restored explicitly. No network waits on training thread.
    """
    def __init__(self,cfg,tag,protocol):
        self.cfg=cfg;self.protocol=plain(protocol);self.pid=digest(self.protocol);self.out=Path(cfg['WORK_ROOT'])/f'{tag}_{self.pid[:12]}';self.out.mkdir(parents=True,exist_ok=True)
        self.idfile=self.out/'run_identity.json';self.last=time.monotonic();self.proc=None;self.active=None;self.latest=None;self.seq=0;self.token=None
        restore=cfg.get('RESTORE_SNAPSHOT','')
        if restore:
            ensure(not self.idfile.exists(),'Restore into fresh WORK_ROOT; local run already exists');self.restore(restore)
        if self.idfile.exists():
            ensure(cfg.get('AUTO_RESUME',True),'Run exists; use a new WORK_ROOT');self.ident=read_json(self.idfile);ensure(self.ident['protocol']==self.protocol,'Resume protocol mismatch')
        else:
            self.ident={'protocol':self.protocol,'run_uuid':uuid.uuid4().hex};write_json(self.idfile,self.ident)
        self.id=digest(self.ident);self.enabled=bool(cfg.get('ENABLE_HF_BACKUP',False));self.repo=cfg.get('HF_REPO','')
        if self.enabled:
            self.token=os.getenv('HF_CHECKPOINT_TOKEN')
            if not self.token:
                try:
                    from kaggle_secrets import UserSecretsClient
                    self.token=UserSecretsClient().get_secret('HF_CHECKPOINT_TOKEN')
                except Exception:pass
            ensure(bool(self.token and self.repo),'HF optional backup requested but repo/token missing')
        print('[RUN ID]',self.id,'resume=',cfg.get('AUTO_RESUME',True),'remote=',self.enabled,flush=True)
    def restore(self,path):
        path=Path(path)
        if path.is_dir():
            manifest=read_json(path/'snapshot_manifest.json');get=lambda n:(path/n).read_bytes();self._restore(manifest,get)
        else:
            with zipfile.ZipFile(path) as z:self._restore(json.loads(z.read('snapshot_manifest.json')),z.read)
    def _restore(self,man,get):
        ensure(man['protocol_id']==self.pid,'Snapshot protocol mismatch');raw=get('run_identity.json');ident=json.loads(raw);ensure(digest(ident)==man['identity'] and ident['protocol']==self.protocol,'Snapshot identity mismatch')
        # Validate the entire snapshot before writing any active run files; install identity last.
        ensure('run_identity.json' in man['files'],'Snapshot identity member missing')
        for n,h in man['files'].items():
            p=Path(n);ensure(not p.is_absolute() and '..' not in p.parts,'Invalid snapshot path');raw=get(n);ensure(hashlib.sha256(raw).hexdigest()==h,'Snapshot SHA mismatch '+n)
        for n in sorted(man['files'],key=lambda q:q=='run_identity.json'):
            atomic_bytes(self.out/n,get(n))
        print('[RESTORE VERIFIED]',len(man['files']),flush=True)
    def put(self,name,rows):
        obj={'identity':self.id,'rows':plain(rows)};write_json(self.out/'units'/f'{name}.json',{'payload':obj,'sha256':digest(obj)})
    def get(self,name):
        p=self.out/'units'/f'{name}.json'
        if not p.exists():return None
        j=read_json(p);ensure(j['sha256']==digest(j['payload']) and j['payload']['identity']==self.id,'Unit hash/identity mismatch '+name);return j['payload']['rows']
    def checkpoint(self,name,payload):
        # Immutable generation then atomic pointer. A crash before pointer commit leaves the previous generation valid.
        p=self.out/f'{name}_{int(payload["step"]):07d}.pt';b.atomic_torch(p,{'identity':self.id,**payload});pointer=self.out/f'{name}.checkpoint.json';write_json(pointer,{'file':p.name,'sha256':sha(p),'identity':self.id,'step':int(payload['step'])})
        for q in self.out.glob(name+'_*.pt'):
            if q!=p:q.unlink()
    def load_checkpoint(self,name):
        pointer=self.out/f'{name}.checkpoint.json'
        if not pointer.exists():return None
        j=read_json(pointer);ensure(j['identity']==self.id and Path(j['file']).name==j['file'],'Training checkpoint pointer mismatch');p=self.out/j['file'];ensure(sha(p)==j['sha256'],'Training checkpoint hash mismatch');d=torch.load(p,map_location='cpu',weights_only=True);ensure(d['identity']==self.id and d['step']==j['step'],'Checkpoint identity/step mismatch');return d
    def tick(self,force=False):
        if self.proc and self.proc.poll() is not None:self.proc=None;self.active=None
        if not force and time.monotonic()-self.last<int(self.cfg.get('CHECKPOINT_INTERVAL_SEC',300)):return
        self.last=time.monotonic();self.seq+=1;paths=[self.idfile]+sorted((self.out/'units').glob('*.json'))+sorted(self.out.glob('*.pt'))+sorted(self.out.glob('*.checkpoint.json'))+sorted(self.out.glob('*_weights.pth'))+([self.out/'model_manifest.json'] if (self.out/'model_manifest.json').is_file() else []);fs={str(p.relative_to(self.out)):p for p in paths};man={'protocol_id':self.pid,'identity':self.id,'files':{n:sha(p) for n,p in fs.items()}};write_json(self.out/'snapshot_manifest.json',man);fs['snapshot_manifest.json']=self.out/'snapshot_manifest.json';p=self.out/'snapshots'/f'{time.time_ns()}_{len(paths)}.zip';b.zip_atomic(p,fs);self.latest=p
        if self.enabled and self.proc is None:
            env=dict(os.environ);env['TRACE_NEXT_TOKEN']=self.token;self.proc=subprocess.Popen([sys.executable,str(HERE/'publish_next.py'),str(p),self.repo,self.id],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True);self.active=p
        keep=set(sorted(p.parent.glob('*.zip'))[-2:]);keep.add(self.active)
        for q in p.parent.glob('*.zip'):
            if q not in keep:q.unlink()
        print('[LOCAL SNAPSHOT]',p.name,'remote wait=0',flush=True)
    def finish(self,rows,plan,extra_files=None):
        df=pd.DataFrame(rows);ensure(len(df)>0 and not df.duplicated(['case_id','method']).any(),'Duplicate rows');atomic_bytes(self.out/'case_metrics.csv',df.to_csv(index=False).encode());write_json(self.out/'plan.json',plan)
        files={k:self.out/k for k in ('run_identity.json','case_metrics.csv','plan.json')};files.update(extra_files or {})
        mark={'schema':'TRACE-NEXT-v1','status':'COMPLETE','identity':self.id,'protocol_id':self.pid,'job':self.protocol['job'],'mode':self.protocol['mode'],'cases':len(plan),'rows':len(df),'files':{n:sha(p) for n,p in files.items()}};write_json(self.out/'NEXT_COMPLETE.json',mark);files['NEXT_COMPLETE.json']=self.out/'NEXT_COMPLETE.json';p=self.out.parent/(self.out.name+'_'+self.ident['run_uuid'][:8]+'_reports.zip');b.zip_atomic(p,files);self.tick(True);print('[COMPLETE]',p,flush=True);return p
