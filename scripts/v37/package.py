"""Make private SC203 notebook scripts without placing private inputs in Git."""
import base64, hashlib, zlib, json, re
from pathlib import Path
from .remote import CACHE, OWNER, ROOT, check

def pack(slug, entry, paths=(), extra=None, kernels=(), datasets=(), gpu=False, internet=False, args=()):
    check()
    assert re.fullmatch('sc203-v37-[a-z0-9-]+',slug)
    files={str(k):Path(k).read_bytes() for k in paths}
    files.update(extra or {})
    for k,v in files.items():
        assert not Path(k).is_absolute() and '..' not in Path(k).parts
        if k.endswith('.py'):compile(v,k,'exec')
    payload={k:base64.b64encode(v).decode() for k,v in files.items()}
    compressed=base64.b64encode(zlib.compress(json.dumps(payload).encode(),9)).decode()
    code=f"""import sys,json,zlib,base64,os,runpy
from pathlib import Path
root=Path('/kaggle/temp/v37')
for k,v in json.loads(zlib.decompress(base64.b64decode({compressed!r}))).items():
    p=root/k
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(base64.b64decode(v))
os.chdir(root)
sys.path.insert(0,str(root))
sys.argv=[{entry!r},*{list(args)!r}]
runpy.run_module({entry!r},run_name='__main__')
"""
    compile(code,'kernel.py','exec')
    assert len(code.encode())<900000,len(code)
    dest=CACHE/'packages'/slug
    dest.mkdir(parents=True,exist_ok=True)
    meta=dict(id=OWNER+'/'+slug,title=slug,code_file='kernel.py',language='python',kernel_type='script',
              is_private=True,enable_gpu=gpu,enable_tpu=False,enable_internet=internet,
              dataset_sources=[n if n in ('aajayagh/sc203-frozen-assets-20261104','maitvng/sc203-v37-val560-r1') else OWNER+'/'+n for n in datasets],kernel_sources=[OWNER+'/'+n for n in kernels],competition_sources=[])
    for k,v in [('kernel.py',code),('kernel-metadata.json',json.dumps(meta,indent=2))]:
        p=dest/k
        if p.exists() and p.read_text()!=v:raise FileExistsError('New version required')
        if not p.exists():p.write_text(v)
    print(slug,len(code),hashlib.sha256(code.encode()).hexdigest())
    return dest
