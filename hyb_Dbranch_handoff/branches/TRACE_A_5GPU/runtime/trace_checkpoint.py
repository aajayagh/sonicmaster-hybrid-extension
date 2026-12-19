"""Atomic local results + optional isolated, non-blocking HF snapshot publisher."""
import os,sys,time,zipfile,subprocess,json,uuid,hashlib
from pathlib import Path
from common import sha,write_json,read_json

def zip_atomic(path, files):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_name(path.name+'.'+uuid.uuid4().hex+'.partial')
    try:
        with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_STORED,allowZip64=True) as z:
            for name,p in sorted(files.items()):z.write(p,name)
        with tmp.open('rb') as f:os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:tmp.unlink(missing_ok=True)
    return path

class Periodic:
    def __init__(self,out,identity,config):
        self.out=Path(out);self.identity=identity;self.cfg=config;self.start=time.monotonic();self.last=self.start;self.proc=None;self.active=None;self.seq=0;self.latest=None;self.status=None
        self.interval=int(config.get('CHECKPOINT_INTERVAL_SEC',300))
        if self.interval<60:raise ValueError('CHECKPOINT_INTERVAL_SEC must be >=60')
        self.enabled=bool(config.get('ENABLE_HF_BACKUP',False));self.repo=str(config.get('HF_REPO','')).strip();self.token=None
        if self.enabled:
            try:
                self.token=os.getenv('HF_CHECKPOINT_TOKEN')
                if not self.token:
                    from kaggle_secrets import UserSecretsClient
                    self.token=UserSecretsClient().get_secret('HF_CHECKPOINT_TOKEN')
                if not self.repo or not self.token:raise ValueError('HF_REPO and HF_CHECKPOINT_TOKEN required')
            except Exception as e:
                self.enabled=False;print('[HF OPTIONAL DISABLED]',type(e).__name__,'local checkpoints continue',flush=True)
        write_json(self.out/'checkpoint_policy.json',{'interval_seconds':self.interval,'auto_resume':False,'local_atomic_per_case':True,'cloud_enabled':self.enabled,'cloud_repo':self.repo if self.enabled else None,'wait_for_cloud':False,'scope':'metrics and case audit only; no raw audio/models'})
    def poll(self):
        if self.proc is not None and self.proc.poll() is not None:
            rc=self.proc.returncode
            if self.status and self.status.is_file():
                try:info=read_json(self.status)
                except Exception:info={'status':'INVALID_WORKER_STATUS'}
            else:info={'status':'NO_WORKER_STATUS'}
            print('[HF SNAPSHOT RESULT]',info.get('status'), 'exit=',rc,flush=True)
            self.proc=None;self.active=None
    def launch(self,path):
        if not self.enabled or self.proc is not None:return
        self.active=path;self.status=self.out/'snapshots'/f'{path.stem}.remote.json'
        env=dict(os.environ);env['TRACE_HF_TOKEN']=self.token
        # The worker owns network I/O and cannot block the main process on retries, rate limits or readback.
        try:
            self.proc=subprocess.Popen([sys.executable,str(Path(__file__).resolve()),'publish',str(path),self.repo,self.identity,str(self.status)],env=env,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
            print('[HF SNAPSHOT START]',path.name,flush=True)
        except Exception as e:print('[HF SNAPSHOT LAUNCH FAILED]',type(e).__name__,flush=True);self.proc=None;self.active=None
    def tick(self,unit_paths,force=False):
        self.poll();now=time.monotonic()
        if not force and now-self.last<self.interval:
            if self.latest and self.latest!=getattr(self,'last_launched',None) and self.proc is None:
                self.launch(self.latest);self.last_launched=self.latest
            return
        self.last=now;self.seq+=1;path=self.out/'snapshots'/f'snapshot_{self.seq:04d}_{len(unit_paths):03d}.zip'
        files={'run_identity.json':self.out/'run_identity.json','shard_plan.json':self.out/'shard_plan.json'}
        files.update({f'units/{p.name}':p for p in unit_paths})
        zip_atomic(path,files);self.latest=path
        print('[LOCAL PERIODIC CHECKPOINT]',path.name,len(unit_paths),'cases; no cloud wait',flush=True)
        if self.proc is None:self.launch(path);self.last_launched=path
        # Keep two latest plus the active immutable upload; no queue of stale snapshots.
        keep=set(sorted(path.parent.glob('snapshot_*.zip'))[-2:]);keep.add(self.active)
        for p in path.parent.glob('snapshot_*.zip'):
            if p not in keep:p.unlink(missing_ok=True)
        write_json(self.out/'checkpoint_status.json',{'local_snapshot':path.name,'cases':len(unit_paths),'remote_running':self.proc is not None,'remote_status_file':str(self.status.name) if self.status else None,'final_cloud_verified_required':False})
    def finish(self,unit_paths):
        self.tick(unit_paths,force=True)
        # Deliberately no wait, join, flush, or mandatory final cloud commit.
        if self.proc is not None:print('[HF STILL RUNNING] final Kaggle output is independent; newest cloud snapshot may not finish before session ends.',flush=True)


def publish(path,repo,identity,status):
    from huggingface_hub import HfApi,hf_hub_download
    path=Path(path);status=Path(status);token=os.environ.pop('TRACE_HF_TOKEN');h=sha(path)
    rel=f'trace-a/{identity}/{path.stem}_{h[:16]}.zip'
    write_json(status,{'status':'UPLOADING','sha256':h,'path':rel})
    try:
        api=HfApi(token=token);api.create_repo(repo_id=repo,repo_type='dataset',private=True,exist_ok=True)
        info=api.repo_info(repo_id=repo,repo_type='dataset')
        if not getattr(info,'private',False):raise RuntimeError('HF destination is not private')
        commit=api.upload_file(path_or_fileobj=str(path),path_in_repo=rel,repo_id=repo,repo_type='dataset',commit_message='TRACE-A periodic metrics snapshot')
        revision=getattr(commit,'oid',None)
        if not revision:raise RuntimeError('Missing commit OID')
        restored=hf_hub_download(repo_id=repo,repo_type='dataset',filename=rel,revision=revision,token=token,force_download=True,etag_timeout=30)
        if sha(restored)!=h:raise RuntimeError('Remote readback mismatch')
        write_json(status,{'status':'VERIFIED','sha256':h,'path':rel,'revision':revision})
    except BaseException as e:
        # Do not serialize exception strings that might include credentials.
        write_json(status,{'status':'ERROR','error_type':type(e).__name__,'sha256':h,'path':rel});raise SystemExit(1)

if __name__=='__main__':
    if len(sys.argv)!=6 or sys.argv[1]!='publish':raise SystemExit('worker only')
    publish(*sys.argv[2:])
