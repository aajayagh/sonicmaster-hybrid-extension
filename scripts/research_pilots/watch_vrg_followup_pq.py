from pathlib import Path
import json,requests,subprocess,sys,time
R=Path('D:/SonicMaster_Reproducing');P=R/'artifacts/12_vrg_followup_checks/pq';S=Path(__file__).parent
receipt=json.loads((P/'submission.json').read_text())
slug=receipt['ref'].rstrip('/').split('/')[-1]
h={'Authorization':'Bearer '+Path('C:/Users/ADMIN/.kaggle/access_token.txt').read_text().strip()}
last=None;start=time.monotonic();failures=0
while time.monotonic()-start<7200:
    try:
        response=requests.get('https://www.kaggle.com/api/v1/kernels/status',headers=h,params={'userName':'aajayagh','kernelSlug':slug},timeout=25)
        response.raise_for_status();state=response.json();failures=0
    except requests.RequestException as exc:
        failures+=1
        print('STATUS REQUEST FAILED',type(exc).__name__,exc.response.status_code if exc.response is not None else None,flush=True)
        if failures>=3:raise RuntimeError('Remote status unknown after network errors') from None
        time.sleep(10);continue
    if state!=last:print('FOLLOWUP REMOTE',state,flush=True)
    if state['status'] in ['complete','error','failed','cancelled']:
        if not (P/'download/download_receipt.json').exists():
            with (P/'download.log').open('a',encoding='utf-8') as log:
                subprocess.run([sys.executable,str(S/'fetch_kernel_output.py'),slug,str(P/'download')],stdout=log,stderr=subprocess.STDOUT,check=True)
        assert state['status']=='complete','PQ job failed; inspect preserved output'
        subprocess.run([sys.executable,str(S/'verify_vrg_followup_pq.py')],check=True);break
    last=state;time.sleep(45)
else:raise TimeoutError('Followup PQ monitoring limit')
