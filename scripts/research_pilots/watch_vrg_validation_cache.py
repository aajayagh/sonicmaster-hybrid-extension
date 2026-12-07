"""Current-task monitor: queue B3 only after an observed free slot, download completed jobs."""
from pathlib import Path
from datetime import datetime,timezone
from concurrent.futures import ThreadPoolExecutor
import json,requests,time,subprocess,sys,os
R=Path(r'D:\SonicMaster_Reproducing');O=R/'artifacts/10_vrg_pilot';V=O/'validation_cache';S=R/'scripts/research_pilots'
headers={'Authorization':'Bearer '+Path(r'C:\Users\ADMIN\.kaggle\access_token.txt').read_text().strip()}
lock=json.loads((V/'batch_lock.json').read_text());started=time.monotonic();last={};futures={};pool=ThreadPoolExecutor(max_workers=2)
def save(name,value):
    p=V/name;t=p.with_suffix('.part');t.write_text(json.dumps(value,indent=2));os.replace(t,p)
def download(i):
    slug=f'sonicmaster-vrg-validation-b{i}';dest=V/f'download_b{i}'
    with (V/f'download_b{i}.log').open('a',encoding='utf-8') as f:
        f.write('\nDOWNLOAD ATTEMPT '+datetime.now(timezone.utc).isoformat()+'\n');f.flush()
        subprocess.run([sys.executable,str(S/'fetch_kernel_output.py'),slug,str(dest)],stdout=f,stderr=subprocess.STDOUT,check=True)
    return json.loads((dest/'download_receipt.json').read_text())
def submitted(i):
    p=V/f'b{i}_submission.json'
    return p.exists() and not json.loads(p.read_text()).get('hasError')
while True:
    assert time.monotonic()-started<9000,'Monitor budget expired; inspect jobs rather than blind restart'
    states={}
    for i in [1,2,3]:
        if not submitted(i):states[str(i)]={'status':'local_pending_free_slot'};continue
        r=requests.get('https://www.kaggle.com/api/v1/kernels/status',headers=headers,params={'userName':'aajayagh','kernelSlug':f'sonicmaster-vrg-validation-b{i}'},timeout=30);r.raise_for_status();state=r.json();states[str(i)]=state
        if state!=last.get(str(i)):print('REMOTE',i,state,flush=True)
        if state['status']=='complete' and i not in futures:
            dest=V/f'download_b{i}/download_receipt.json'
            if dest.exists():states[str(i)]['download']='complete'
            else:
                print('DOWNLOAD START',i,flush=True);futures[i]=pool.submit(download,i)
        if i in futures:
            if futures[i].done():
                receipt=futures[i].result();states[str(i)]['download']='complete';states[str(i)]['download_files']=len(receipt['files'])
            else:states[str(i)]['download']='running'
        elif (V/f'download_b{i}/download_receipt.json').exists():states[str(i)]['download']='complete'
    if not submitted(3) and any(states[str(i)]['status'] in ['complete','error','failed','cancelled'] for i in [1,2]):
        active=sum(s['status'] in ['running','queued'] for s in states.values())
        if active<2:
            old=V/'b3_submission.json'
            if old.exists():
                rejection=json.loads(old.read_text())
                assert rejection.get('hasError') and 'Maximum batch GPU session count' in rejection.get('error','')
                archive=V/'b3_submission_rejected_slot_limit.json';assert not archive.exists();os.replace(old,archive)
            q=requests.get('https://www.kaggle.com/api/v1/kernels/quota',headers=headers,timeout=30);q.raise_for_status();g=q.json()['gpuQuota']
            available=g['totalTimeAllowed']['seconds']-g['timeUsed']['seconds']-g.get('timeReserved',{}).get('seconds',0);assert available>=3600
            payload=json.loads((V/'b3_payload.json').read_text())
            r=requests.post('https://www.kaggle.com/api/v1/kernels/push',headers=headers,json=payload,timeout=90);r.raise_for_status();result=r.json()
            save('b3_submission.json',result);print('SUBMITTED B3 AFTER FREE SLOT',result,flush=True)
            assert not result.get('hasError') and not result.get('error'),'New refusal needs manual review'
            states['3']={'status':'submitted_after_free_slot'}
    save('status.json',dict(updated_utc=datetime.now(timezone.utc).isoformat(),status='running',batches=states,samples_new=252,samples_reused=28,confirmation='not_run',candidate_scoring='pending_validation_cache_audit'))
    if all(s.get('status')=='complete' and s.get('download')=='complete' for s in states.values()):
        save('status.json',dict(updated_utc=datetime.now(timezone.utc).isoformat(),status='downloaded_pending_audit',batches=states,samples_new=252,samples_reused=28,confirmation='not_run',candidate_scoring='pending_validation_cache_audit'))
        print('ALL3 BATCHES DOWNLOADED; audit required',flush=True);break
    if any(s.get('status') in ['error','failed','cancelled'] for s in states.values()):
        raise RuntimeError('A validation job did not complete; inspect committed outputs before further work')
    last={k:{x:y for x,y in v.items() if not x.startswith('download')} for k,v in states.items()}
    time.sleep(45)
pool.shutdown()
