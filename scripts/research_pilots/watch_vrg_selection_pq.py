"""Monitor the already-submitted private PQ job; no submissions or confirmation work."""
from pathlib import Path
from datetime import datetime,timezone
import json,time,subprocess,sys,requests,os
R=Path(r'D:\\SonicMaster_Reproducing')
O=R/'artifacts/10_vrg_pilot'
P=O/'selection_pq'
S=R/'scripts/research_pilots'
slug='sonicmaster-vrg-selection-pq'
receipt=json.loads((P/'submission.json').read_text())
assert receipt['kernelId'] and not receipt.get('hasError')
headers={'Authorization':'Bearer '+Path(r'C:\\Users\\ADMIN\\.kaggle\\access_token.txt').read_text().strip()}
started=time.monotonic()
last=None
network_failures=0
while time.monotonic()-started<7200:
    try:
        response=requests.get('https://www.kaggle.com/api/v1/kernels/status',headers=headers,
            params={'userName':'aajayagh','kernelSlug':slug},timeout=30)
        response.raise_for_status()
        state=response.json()
        network_failures=0
    except requests.RequestException as exc:
        network_failures+=1
        print('PQ STATUS NETWORK ERROR',type(exc).__name__,'attempt',network_failures,flush=True)
        if network_failures>=3:
            raise RuntimeError('PQ status connection unavailable; job is not automatically considered failed') from None
        time.sleep(15)
        continue
    status=dict(updated_utc=datetime.now(timezone.utc).isoformat(),remote=state,
                status=state['status'],kernel='aajayagh/'+slug,confirmation='not_run')
    tmp=P/'status.part'
    tmp.write_text(json.dumps(status,indent=2))
    os.replace(tmp,P/'status.json')
    if state!=last:
        print('VRG PQ REMOTE',state,flush=True)
    if state['status'] in ['complete','error','failed','cancelled']:
        if not (P/'download/download_receipt.json').exists():
            with (P/'download.log').open('a',encoding='utf-8') as log:
                log.write('\nDOWNLOAD ATTEMPT '+datetime.now(timezone.utc).isoformat()+'\n');log.flush()
                subprocess.run([sys.executable,str(S/'fetch_kernel_output.py'),slug,str(P/'download')],
                               stdout=log,stderr=subprocess.STDOUT,check=True)
        if state['status']!='complete':
            raise RuntimeError('PQ job did not complete; committed outputs downloaded for diagnosis')
        print('VRG PQ DOWNLOADED; verifying and applying the frozen rule',flush=True)
        subprocess.run([sys.executable,str(S/'verify_select_vrg_pq.py')],check=True)
        subprocess.run([sys.executable,str(S/'report_vrg_validation.py')],check=True)
        status.update(status='complete_verified',local_verification='../selection_analysis/pq_verification.json')
        (P/'status.json').write_text(json.dumps(status,indent=2))
        print('VRG PQ VERIFICATION AND REPORT COMPLETE; confirmation still unopened',flush=True)
        break
    last=state
    time.sleep(45)
else:
    raise TimeoutError('Monitoring limit reached; inspect state before resuming')
