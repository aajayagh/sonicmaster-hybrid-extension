"""Download committed Kaggle artifacts without forwarding API auth to storage."""
import argparse, concurrent.futures, hashlib, json, os
from pathlib import Path, PurePosixPath
import requests

p=argparse.ArgumentParser();p.add_argument('slug');p.add_argument('destination');p.add_argument('--metadata-only',action='store_true');a=p.parse_args()
root=Path(a.destination).resolve();root.mkdir(parents=True,exist_ok=True)
headers={'Authorization':'Bearer '+Path(r'C:\Users\ADMIN\.kaggle\access_token.txt').read_text().strip()}
params={'userName':'aajayagh','kernelSlug':a.slug,'pageSize':100}
files=[];logs=[]
while True:
    r=requests.get('https://www.kaggle.com/api/v1/kernels/output',params=params,headers=headers,timeout=45);r.raise_for_status();d=r.json()
    files.extend(d.get('files',[]))
    if d.get('log'):logs.append(d['log'])
    if not d.get('nextPageToken'):break
    params['pageToken']=d['nextPageToken']
all_count=len(files)
if a.metadata_only:files=[f for f in files if f['fileName'].endswith('.json')]
files.sort(key=lambda f:int(f.get('totalBytes',0)))
print('FILES',len(files),'of',all_count,flush=True)
def fetch(f):
    name=f['fileName'];rel=PurePosixPath(name)
    if rel.is_absolute() or '..' in rel.parts:raise ValueError('Unsafe output path')
    dst=(root/Path(*rel.parts)).resolve()
    # Windows can return the extended-length prefix for an existing file only.
    checked=Path(str(dst).removeprefix('\\\\?\\'))
    checked.relative_to(Path(str(root).removeprefix('\\\\?\\')))
    dst=checked
    dst.parent.mkdir(parents=True,exist_ok=True)
    size=int(f.get('totalBytes',0))
    if not dst.exists() or dst.stat().st_size!=size:
        part=dst.with_suffix(dst.suffix+'.part')
        with requests.get(f['url'],stream=True,timeout=90) as rr:
            rr.raise_for_status()
            with part.open('wb') as out:
                for block in rr.iter_content(1024*1024):out.write(block)
        if size and part.stat().st_size!=size:raise ValueError('Size mismatch: '+name)
        os.replace(part,dst)
    h=hashlib.sha256()
    with dst.open('rb') as inp:
        for block in iter(lambda:inp.read(1024*1024),b''):h.update(block)
    print('OK',name,flush=True)
    return {'path':name,'bytes':dst.stat().st_size,'sha256':h.hexdigest()}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:receipts=list(pool.map(fetch,files))
(root/'download_receipt.json').write_text(json.dumps({'kernel':'aajayagh/'+a.slug,'metadata_only':a.metadata_only,'listed_files':all_count,'files':receipts},indent=2))
(root/'kernel_log.json').write_text(json.dumps(logs))
print('COMPLETE',len(receipts),flush=True)
