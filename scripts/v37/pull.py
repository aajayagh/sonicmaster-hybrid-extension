"""Read-only download of selected result files to the SC203 private cache."""
from .remote import CACHE, check, OWNER, output_pages, authenticate
from pathlib import Path
import re,json,sys,hashlib,requests,os
from concurrent.futures import ThreadPoolExecutor

def get(api,slug,pattern,dest=None):
    check()
    assert re.fullmatch(r'sc203-(v5-c3[a-z0-9-]*|v5-b6-[a-z0-9-]+|v36-scorer-assets-r1|v37-[a-z0-9-]+)',slug)
    root=dest or CACHE/'pull'/slug
    paths=[]
    for page in output_pages(api,OWNER+'/'+slug):
        for item in page.files:
            if not re.search(pattern,item.file_name):continue
            p=root/item.file_name
            assert p.resolve().is_relative_to(root.resolve())
            if not p.exists():
                check()
                data=requests.get(item.url,timeout=120)
                if data.status_code!=200: raise ValueError('download HTTP '+str(data.status_code))
                if p.suffix=='.json':json.loads(data.content)
                p.parent.mkdir(parents=True,exist_ok=True)
                with p.open('xb') as f:f.write(data.content)
            paths.append(p)
    print(slug,len(paths),[p.name for p in paths][:15],flush=True)
    return paths

if __name__=='__main__':
    check()
    api=authenticate(OWNER)
    inputs={'c3d-r04-controls-1-v2':'cases.zip$|contract.json$', 'c3d-r04-controls-2-v2':'cases.zip$|contract.json$',
        'c3-score-r1':r'(summary|spectral|pq|protocol)\.json$', 'c3-radar-r1':'clean_radar.json$',
        'b6-score-r2':r'b6/.*\.(json|csv|md)$','c3d-r04-recover-local-v1':r'c3d/protocol.json$'}
    def one(item):
        try:get(api,'sc203-v5-'+item[0],item[1])
        except Exception as e:print(item[0],type(e).__name__,getattr(getattr(e,'response',None),'status_code',None))
    with ThreadPoolExecutor(max_workers=2) as pool:list(pool.map(one,inputs.items()))
