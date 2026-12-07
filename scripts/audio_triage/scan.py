"""Resumable local scan, bounded workers and content checks on every new result."""
import argparse
import concurrent.futures as cf
import hashlib
import json
import time
import traceback
from core import CONFIG,OUT,ROOT,VERSION,save,scan_one

def main():
    p=argparse.ArgumentParser();p.add_argument('--limit',type=int);p.add_argument('--ids',nargs='*');p.add_argument('--workers',type=int,default=2);p.add_argument('--available',action='store_true');a=p.parse_args()
    rows=json.loads((OUT/'inventory.json').read_text())
    if a.available: rows=[r for r in rows if all((ROOT/x['path']).exists() for x in r['assets'].values())]
    if a.ids: rows=[r for r in rows if r['sample_id'] in a.ids]
    if a.limit: rows=sorted(rows,key=lambda r:not r['known_listening'])[:a.limit]
    config=OUT/'protocol.json'
    if config.exists() and json.loads(config.read_text())!=CONFIG:
        raise ValueError('Protocol changed; use a separate output version')
    save(config,CONFIG)
    pending=[]
    for r in rows:
        f=OUT/'samples'/f"{r['sample_id']}.json"
        if not f.exists(): pending.append(r);continue
        existing=json.loads(f.read_text())
        if existing['version']!=VERSION or existing['hashes']!={k:v['sha256'] for k,v in r['assets'].items()}:
            raise ValueError('Stale result: '+r['sample_id'])
    started=time.time(); done=len(rows)-len(pending);errors=[]
    def progress():
        save(OUT/'scan_status.json',{'expected':len(rows),'done':done,'pending':len(rows)-done,'errors':errors,
                                   'elapsed_seconds':time.time()-started,'workers':a.workers,'complete':done==len(rows) and not errors})
    progress()
    with cf.ProcessPoolExecutor(max_workers=a.workers) as pool:
        futures={pool.submit(scan_one,r):r['sample_id'] for r in pending}
        for future in cf.as_completed(futures):
            sid=futures[future]
            try:
                result=future.result();done+=1
                if done%25==0 or len(rows)<30:
                    print(json.dumps({'done':done,'expected':len(rows),'last':result}),flush=True)
            except Exception as exc:
                errors.append({'sample_id':sid,'error':str(exc),'traceback':traceback.format_exc()})
                print(json.dumps({'failed':sid,'error':str(exc)}),flush=True)
                if len(errors)>=5: raise RuntimeError('Stopping after five failures')
            progress()
    progress()
    if errors: raise RuntimeError('Some audio could not be scanned')

if __name__=='__main__':main()
