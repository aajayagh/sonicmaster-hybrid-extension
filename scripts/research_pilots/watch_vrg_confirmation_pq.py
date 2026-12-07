from pathlib import Path
import json,requests,subprocess,sys,time
R=Path('D:/SonicMaster_Reproducing');O=R/'artifacts/10_vrg_pilot';P=O/'confirmation_pq';S=Path(__file__).parent
h={'Authorization':'Bearer '+Path('C:/Users/ADMIN/.kaggle/access_token.txt').read_text().strip()}
last=None;start=time.monotonic();errors=0
while time.monotonic()-start<7200:
    try:
        r=requests.get('https://www.kaggle.com/api/v1/kernels/status',headers=h,
            params={'userName':'aajayagh','kernelSlug':'sonicmaster-vrg-confirmation-pq'},timeout=25)
        r.raise_for_status();state=r.json();errors=0
    except requests.RequestException:
        errors+=1
        if errors>=3:raise RuntimeError('PQ monitor network unavailable; job status unknown') from None
        time.sleep(10);continue
    if state!=last:print('CONFIRMATION PQ',state,flush=True)
    if state['status'] in ['complete','error','failed','cancelled']:
        if not (P/'download/download_receipt.json').exists():
            with (P/'download.log').open('a',encoding='utf-8') as log:
                subprocess.run([sys.executable,str(S/'fetch_kernel_output.py'),'sonicmaster-vrg-confirmation-pq',str(P/'download')],stdout=log,stderr=subprocess.STDOUT,check=True)
        assert state['status']=='complete','Confirmation PQ failed; outputs preserved'
        subprocess.run([sys.executable,str(S/'verify_vrg_confirmation_pq.py')],check=True)
        break
    last=state;time.sleep(45)
else:raise TimeoutError('Confirmation PQ monitor limit')
