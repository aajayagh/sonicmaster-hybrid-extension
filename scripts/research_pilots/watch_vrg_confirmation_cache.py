"""Current-turn monitor; obey two GPU sessions including the selection FAD job."""
from pathlib import Path
from datetime import datetime,timezone
from concurrent.futures import ThreadPoolExecutor
import json,os,requests,time,sys,subprocess
R=Path('D:/SonicMaster_Reproducing');O=R/'artifacts/10_vrg_pilot';C=O/'confirmation_cache';S=Path(__file__).parent
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def save(p,x):
    t=p.with_suffix('.part');t.write_text(json.dumps(x,indent=2));os.replace(t,p)
headers={'Authorization':'Bearer '+Path('C:/Users/ADMIN/.kaggle/access_token.txt').read_text().strip()}
def state(slug):
    for attempt in range(3):
        try:
            r=requests.get('https://www.kaggle.com/api/v1/kernels/status',headers=headers,
                params={'userName':'aajayagh','kernelSlug':slug},timeout=25)
            r.raise_for_status();return r.json()
        except requests.RequestException:
            if attempt==2:raise RuntimeError('Network unavailable; do not treat as Kaggle job failure') from None
            time.sleep(10)
def fetch(slug,dest,logpath,metadata=False):
    if (dest/'download_receipt.json').exists():return
    with logpath.open('a',encoding='utf-8') as f:
        f.write('\nDOWNLOAD ATTEMPT '+datetime.now(timezone.utc).isoformat()+'\n');f.flush()
        cmd=[sys.executable,str(S/'fetch_kernel_output.py'),slug,str(dest)]
        if metadata:cmd.append('--metadata-only')
        subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True)
def submit(i):
    path=C/f'b{i}_submission.json';assert not path.exists()
    r=requests.get('https://www.kaggle.com/api/v1/kernels/quota',headers=headers,timeout=25);r.raise_for_status();q=r.json()['gpuQuota']
    free=q['totalTimeAllowed']['seconds']-q['timeUsed']['seconds']-q.get('timeReserved',{}).get('seconds',0)
    smoke=read(O/'download_cache_smoke/vrg_cache_smoke/receipts.json')
    estimate=sum(x['seconds'] for x in smoke)/28*70*1.3+600
    assert free>=7200 and 2*estimate<.7*free
    save(C/f'b{i}_budget.json',dict(recorded_utc=datetime.now(timezone.utc).isoformat(),quota=q,
        available_seconds=free,estimate_seconds=estimate,cap_seconds=3600))
    r=requests.post('https://www.kaggle.com/api/v1/kernels/push',headers=headers,json=read(C/f'b{i}_payload.json'),timeout=60)
    r.raise_for_status();receipt=r.json();save(path,receipt)
    assert not receipt.get('hasError') and not receipt.get('error'),'Submission rejected; manual review needed'
    print('CONFIRMATION SUBMITTED',i,receipt['kernelId'],flush=True)
def main():
    started=time.monotonic();last={};futures={}
    terminal=['error','failed','cancelled']
    with ThreadPoolExecutor(max_workers=2) as pool:
        while time.monotonic()-started<10800:
            states={}
            stage=state('sonicmaster-vrg-stage-confirmation');states['stage']=stage
            fad=state('sonicmaster-vrg-selection-fad');states['selection_fad']=fad
            save(O/'selection_fad/status.json',dict(updated_utc=datetime.now(timezone.utc).isoformat(),remote=fad,status=fad['status']))
            if stage['status']=='complete' and not (C/'batch_lock.json').exists():
                fetch('sonicmaster-vrg-stage-confirmation',C/'download_stage',C/'stage_download.log',True)
                subprocess.run([sys.executable,str(S/'prepare_vrg_confirmation_cache.py')],check=True)
            elif stage['status'] in terminal:
                fetch('sonicmaster-vrg-stage-confirmation',C/'download_stage',C/'stage_download.log',True)
                raise RuntimeError('Confirmation staging failed; logs saved')
            active=int(fad['status'] in ['running','queued'])
            for i in [1,2]:
                if not (C/f'b{i}_submission.json').exists():
                    states[str(i)]={'status':'local_pending'};continue
                assert not read(C/f'b{i}_submission.json').get('hasError')
                remote=state(f'sonicmaster-vrg-confirmation-b{i}');states[str(i)]=remote
                active+=int(remote['status'] in ['running','queued'])
                if remote['status'] in terminal:
                    fetch(f'sonicmaster-vrg-confirmation-b{i}',C/f'download_b{i}',C/f'b{i}_download.log')
                    raise RuntimeError('Confirmation inference failed; inspect committed artifacts')
                dest=C/f'download_b{i}'
                if remote['status']=='complete' and i not in futures and not (dest/'download_receipt.json').exists():
                    futures[i]=pool.submit(fetch,f'sonicmaster-vrg-confirmation-b{i}',dest,C/f'b{i}_download.log')
                if i in futures and futures[i].done():futures[i].result()
                states[str(i)]['download']='complete' if (dest/'download_receipt.json').exists() else 'pending_or_running'
            if (C/'batch_lock.json').exists():
                for i in [1,2]:
                    if states[str(i)]['status']=='local_pending' and active<2:
                        submit(i);states[str(i)]={'status':'submitted'};active+=1
            for key,value in states.items():
                if last.get(key)!=value:print('CONFIRMATION MONITOR',key,value,flush=True)
            complete=all(states[str(i)].get('download')=='complete' for i in [1,2])
            save(C/'status.json',dict(status='downloaded_pending_audit' if complete else 'running',
                updated_utc=datetime.now(timezone.utc).isoformat(),states=states,samples=140,sources=20,
                selected={'branch':'blend','coefficient':.1},candidate_scoring='pending_cache_audit'))
            if complete:
                print('CONFIRMATION CACHE140 DOWNLOADED; audit before scoring',flush=True);return
            last=states
            time.sleep(45)
    raise TimeoutError('Confirmation monitor limit; inspect before resume')
if __name__=='__main__':main()
