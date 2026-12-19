"""Verified local resume and opt-in immutable remote backup, inherited from C1."""
from pathlib import Path
import os,sys,hashlib,uuid,time,zipfile,subprocess,json
import torch,pandas as pd
import trace_b2 as b
from common import digest,sha,write_json,read_json,plain,atomic_bytes
HERE=Path(__file__).resolve().parent
def ensure(cond,msg):
    if not cond: raise RuntimeError(msg)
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
