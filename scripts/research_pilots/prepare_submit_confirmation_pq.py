"""Measure all locked confirmation branches once, irrespective of confirmation CPU result."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,json,hashlib,requests,subprocess,sys
R=Path('D:/SonicMaster_Reproducing');O=R/'artifacts/10_vrg_pilot';C=O/'confirmation_cache';A=O/'confirmation_analysis';P=O/'confirmation_pq';S=Path(__file__).parent
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,x):p.write_text(json.dumps(x,indent=2),encoding='utf-8')
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--submit',action='store_true');args=parser.parse_args()
    P.mkdir(exist_ok=True)
    if (P/'submission.json').exists():print('CONFIRMATION PQ ALREADY SUBMITTED');return
    locked=read(C/'confirmation_lock.json')
    assert locked['selected_coefficients_lock_sha256']==sha(O/'selection_analysis/selected_coefficients_lock.json')
    verified=read(A/'cpu_verification.json');assert verified['status']=='passed' and verified['scores_sha256']==sha(A/'scores.json')
    if not (A/'independent_cpu_audit.json').exists():
        subprocess.run([sys.executable,str(S/'audit_vrg_confirmation_cpu.py')],check=True)
    independent=read(A/'independent_cpu_audit.json')
    assert independent['status']=='passed' and independent['scores_sha256']==sha(A/'scores.json')
    assert independent['summary_sha256']==sha(A/'summary.json') and independent['guard_sha256']==sha(A/'target_guards.json')
    scores={(r['sample_id'],r['branch'],r['coefficient']):r for r in read(A/'scores.json')}
    index=read(A/'cache_index.json');samples={}
    for rec in locked['records']:
        sid=rec['id'];samples[sid]=dict(source_id=rec['source_id'],float_sha256=index[sid]['float_sha256'],
            common_frames=scores[(sid,'sonicmaster',0)]['common_frames'],
            expected_pcm={b+':'+str(k):scores[(sid,b,k)]['pcm_sha256'] for b,k in locked['branches']})
    old=read(O/'selection_pq/pq_lock.json')
    lock=dict(created_utc=datetime.now(timezone.utc).isoformat(),cohort='frozen confirmation20; one-shot',
        selected_coefficients_lock_sha256=sha(O/'selection_analysis/selected_coefficients_lock.json'),
        confirmation_lock_sha256=sha(C/'confirmation_lock.json'),cpu_scores_sha256=sha(A/'scores.json'),
        branches=locked['PQ_branches'],samples=samples,package=old['package'],model=old['model'],
        script_cap_seconds=3600,recipe=old['recipe'],retuning=False)
    source=(S/'vrg_selection_pq.py').read_text(encoding='utf-8')
    source=source.replace('/kaggle/working/vrg_selection_pq','/kaggle/working/vrg_confirmation_pq')
    source=source.replace('==280','==140').replace('samples=280','samples=140').replace('sources=40','sources=20')
    source=source.replace('280*','140*').replace("'/280'","'/140'")
    source=source.replace("confirmation='not_run'","confirmation='one_shot_locked_candidate'")
    source=source.replace('coefficient_selected=False','coefficient_selected=True')
    source='PQ_LOCK='+repr(lock)+'\n'+source;compile(source,'confirmation_pq.py','exec')
    payload={k:v for k,v in read(O/'selection_pq/payload.json').items() if k!='text'}
    payload.update(slug='aajayagh/sonicmaster-vrg-confirmation-pq',newTitle='SonicMaster VRG Confirmation PQ',text=source,
        kernelDataSources=['aajayagh/sonicmaster-vrg-confirmation-b1','aajayagh/sonicmaster-vrg-confirmation-b2'])
    save(P/'pq_lock.json',lock);save(P/'payload.json',payload)
    print('CONFIRMATION PQ PREPARED 700 rows, fixed blend0.1')
    if not args.submit:return
    h={'Authorization':'Bearer '+Path('C:/Users/ADMIN/.kaggle/access_token.txt').read_text().strip()}
    q=requests.get('https://www.kaggle.com/api/v1/kernels/quota',headers=h,timeout=25);q.raise_for_status();quota=q.json()['gpuQuota']
    free=quota['totalTimeAllowed']['seconds']-quota['timeUsed']['seconds']-quota.get('timeReserved',{}).get('seconds',0)
    estimate=read(O/'selection_pq/download/vrg_selection_pq/status.json')['seconds']/2*1.3+300
    assert 3600<.7*free
    save(P/'budget.json',dict(quota=quota,available_seconds=free,estimated_seconds=estimate,cap_seconds=3600))
    r=requests.post('https://www.kaggle.com/api/v1/kernels/push',headers=h,json=payload,timeout=60);r.raise_for_status();receipt=r.json();save(P/'submission.json',receipt)
    assert not receipt.get('hasError') and not receipt.get('error')
    save(P/'status.json',dict(status='submitted',updated_utc=datetime.now(timezone.utc).isoformat(),kernel=payload['slug']))
    print(json.dumps(receipt),flush=True)
    # Both cache jobs are already committed. Use the second GPU slot for the
    # independent secondary metric; do not wait for or condition FAD on PQ.
    subprocess.run([sys.executable,str(S/'prepare_submit_vrg_fad.py'),'--partition','confirmation','--submit'],check=True)
    subprocess.run([sys.executable,str(S/'package_vrg_confirmation_listening.py')],check=True)
if __name__=='__main__':main()
