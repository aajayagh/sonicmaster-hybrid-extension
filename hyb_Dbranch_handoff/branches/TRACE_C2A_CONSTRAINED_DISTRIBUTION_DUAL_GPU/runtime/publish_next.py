"""Optional subprocess, never waits on caller; verify private immutable remote readback."""
import os,sys,hashlib,json
from pathlib import Path
from huggingface_hub import HfApi,hf_hub_download
p,repo,identity=sys.argv[1:];p=Path(p);status=p.with_suffix('.remote.json')
def sha(q):
 h=hashlib.sha256()
 with open(q,'rb') as f:
  for chunk in iter(lambda:f.read(8<<20),b''):h.update(chunk)
 return h.hexdigest()
def save(v):
 t=status.with_suffix('.tmp');t.write_text(json.dumps(v));os.replace(t,status)
try:
 token=os.environ.pop('TRACE_NEXT_TOKEN');api=HfApi(token=token);api.create_repo(repo_id=repo,repo_type='dataset',private=True,exist_ok=True)
 if not api.repo_info(repo_id=repo,repo_type='dataset').private:raise RuntimeError('private repo required')
 h=sha(p);rel=f'trace-next/{identity}/{p.stem}_{h[:12]}.zip';c=api.upload_file(path_or_fileobj=str(p),path_in_repo=rel,repo_id=repo,repo_type='dataset',commit_message='TRACE checkpoint');q=hf_hub_download(repo,rel,repo_type='dataset',revision=c.oid,token=token,force_download=True)
 if sha(q)!=h:raise RuntimeError('Readback mismatch')
 save(dict(status='VERIFIED',path=rel,revision=c.oid,sha256=h))
except BaseException as e:save(dict(status='ERROR',type=type(e).__name__));raise SystemExit(1)
