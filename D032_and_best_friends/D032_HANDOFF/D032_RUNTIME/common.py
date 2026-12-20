import hashlib,json,os,io,zipfile,tempfile
from pathlib import Path
def sha(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def readj(p):return json.loads(Path(p).read_text())
def atomic(p,data):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    t=p.with_name(p.name+'.part')
    with open(t,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
    os.replace(t,p)
def js(p,obj):atomic(p,json.dumps(obj,sort_keys=True,allow_nan=True).encode())
def valid(path,token):
    path=Path(path);done=path.with_name(path.name+'.done.json')
    try:
        j=readj(done);return j['token']==token and j['sha256']==sha(path)
    except (OSError,KeyError,ValueError):return False
def mark(path,token):js(str(path)+'.done.json',dict(token=token,sha256=sha(path)))
def config():
    import sys
    d=readj(sys.argv[1]);d['out']=Path(d['out']);d['root']=Path(d['root']);return d
def checkpoint_write(path,state,token):
    import torch
    b=io.BytesIO();torch.save(state,b);data=b.getvalue()
    t=Path(str(path)+'.part');t.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(t,'w',compression=zipfile.ZIP_STORED) as z:
        z.writestr('state.pt',data);z.writestr('identity.json',json.dumps(dict(token=token,sha256=hashlib.sha256(data).hexdigest())))
    os.replace(t,path)
def checkpoint_read(path,token,map_location='cpu'):
    import torch
    with zipfile.ZipFile(path) as z:
        assert set(z.namelist())=={'state.pt','identity.json'}
        j=json.loads(z.read('identity.json'));b=z.read('state.pt')
    assert j==dict(token=token,sha256=hashlib.sha256(b).hexdigest()),'Checkpoint identity/hash mismatch'
    return torch.load(io.BytesIO(b),map_location=map_location,weights_only=True)
