from pathlib import Path
import requests,json,time,threading,concurrent.futures
R=Path(r'D:\SonicMaster_Reproducing');O=R/'artifacts/10_vrg_pilot';C=O/'metadata_cache';C.mkdir(exist_ok=True)
records=json.loads((O/'manifest.json').read_text());targets=[x['id'] for x in records if x['partition']=='selection']
BASE='https://huggingface.co/datasets/amaai-lab/SonicMasterDataset/resolve/04cc0dd51ff748b41373308d9ee152796c840233/'
lock=threading.Lock();cache={}
def get(n):
 with lock:
  if n in cache:return cache[n]
  p=C/f'{n:05d}.json'
  if p.exists():d=[json.loads(l) for l in p.read_text().splitlines()]
  else:
   for attempt in range(5):
    r=requests.get(BASE+f'{n:05d}.json',timeout=60)
    if r.status_code==429:time.sleep(min(float(r.headers.get('Retry-After','10')),60));continue
    r.raise_for_status();p.write_text(r.text);d=[json.loads(l) for l in r.text.splitlines()];break
   else:raise RuntimeError('metadata retries exhausted')
  assert [x['id'] for x in d]==sorted(x['id'] for x in d);cache[n]=d;return d
index=json.loads((R/'artifacts/06_discovery70/stage_result/test_audio_shard_index.json').read_text());last=max(int(Path(x['parquet']).stem) for x in index)
found=[]
for sid in targets:
 lo,hi=1,last
 while lo<=hi:
  mid=(lo+hi)//2;d=get(mid)
  if sid<d[0]['id']:hi=mid-1
  elif sid>d[-1]['id']:lo=mid+1
  else:
   x=next(x for x in d if x['id']==sid);assert x['meta']['split']=='val';found.append(dict(sample_id=sid,parquet=f'data/{mid:05d}.parquet'));break
 else:raise RuntimeError('not found '+sid)
 print('INDEX',sid,found[-1]['parquet'],flush=True)
(O/'selection_audio_index.json').write_text(json.dumps(found,indent=2));print('INDEX COMPLETE',len(found),flush=True)
