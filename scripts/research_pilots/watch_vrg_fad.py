from pathlib import Path
from datetime import datetime,timezone
import argparse,json,requests,time,subprocess,sys
R=Path('D:/SonicMaster_Reproducing');O=R/'artifacts/10_vrg_pilot';S=Path(__file__).parent
parser=argparse.ArgumentParser();parser.add_argument('partition',choices=['selection','confirmation']);a=parser.parse_args()
P=O/(a.partition+'_fad');slug='sonicmaster-vrg-'+a.partition+'-fad'
h={'Authorization':'Bearer '+Path('C:/Users/ADMIN/.kaggle/access_token.txt').read_text().strip()}
last=None;start=time.monotonic();failures=0
while time.monotonic()-start<7200:
    try:
        r=requests.get('https://www.kaggle.com/api/v1/kernels/status',headers=h,params={'userName':'aajayagh','kernelSlug':slug},timeout=25)
        r.raise_for_status();state=r.json();failures=0
    except requests.RequestException:
        failures+=1
        if failures>=3:raise RuntimeError('FAD monitoring network unavailable; not proof of job failure') from None
        time.sleep(10);continue
    if state!=last:print('FAD REMOTE',state,flush=True)
    if state['status'] in ['complete','error','failed','cancelled']:
        if not (P/'download/download_receipt.json').exists():
            with (P/'download.log').open('a',encoding='utf-8') as log:
                subprocess.run([sys.executable,str(S/'fetch_kernel_output.py'),slug,str(P/'download')],stdout=log,stderr=subprocess.STDOUT,check=True)
        assert state['status']=='complete','FAD job failed; preserved logs require diagnosis'
        subprocess.run([sys.executable,str(S/'verify_vrg_locked_fad.py'),a.partition],check=True)
        break
    last=state;time.sleep(45)
else:raise TimeoutError('FAD monitor limit')
