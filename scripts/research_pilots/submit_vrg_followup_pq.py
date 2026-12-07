from pathlib import Path
from datetime import datetime,timezone
import json,hashlib,requests
R=Path('D:/SonicMaster_Reproducing');V=R/'artifacts/10_vrg_pilot';O=R/'artifacts/12_vrg_followup_checks';P=O/'pq';S=Path(__file__).parent
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(name,x):(P/name).write_text(json.dumps(x,indent=2,allow_nan=False),encoding='utf-8')
def main():
    P.mkdir(exist_ok=True)
    if (P/'submission.json').exists():
        receipt=read(P/'submission.json');assert not receipt.get('hasError') and not receipt.get('error')
        print('FOLLOWUP PQ ALREADY SUBMITTED');return
    level=read(O/'level_lock.json');assert level['status']=='exports_verified_before_PQ'
    assert level['recipe_sha256']==sha(S/'vrg_followup_recipe.py') and level['protocol_sha256']==sha(O/'PROTOCOL.md')
    old=read(V/'confirmation_pq/pq_lock.json')
    lock=dict(created_utc=datetime.now(timezone.utc).isoformat(),level_lock_sha256=sha(O/'level_lock.json'),protocol_sha256=sha(O/'PROTOCOL.md'),
        samples=level['samples'],branches=level['branches'],package=old['package'],model=old['model'],
        recipe_sha256=sha(S/'vrg_followup_recipe.py'),runner_sha256=sha(S/'vrg_followup_pq.py'),script_cap_seconds=3600,retuning=False)
    source='FOLLOWUP_LOCK='+repr(lock)+'\n'+(S/'vrg_followup_pq.py').read_text(encoding='utf-8').replace('# __RECIPE__',(S/'vrg_followup_recipe.py').read_text(encoding='utf-8'))
    compile(source,'vrg_followup_pq.py','exec')
    payload={k:v for k,v in read(V/'confirmation_pq/payload.json').items() if k!='text'}
    payload.update(slug='aajayagh/sonicmaster-vrg-level-check',newTitle='SonicMaster VRG Level-Matched Check',text=source)
    save('pq_lock.json',lock);save('payload.json',payload)
    h={'Authorization':'Bearer '+Path('C:/Users/ADMIN/.kaggle/access_token.txt').read_text().strip()}
    q=requests.get('https://www.kaggle.com/api/v1/kernels/quota',headers=h,timeout=25);q.raise_for_status();quota=q.json()['gpuQuota']
    free=quota['totalTimeAllowed']['seconds']-quota['timeUsed']['seconds']-quota.get('timeReserved',{}).get('seconds',0)
    old_status=read(V/'confirmation_pq/download/vrg_confirmation_pq/status.json')
    estimate=old_status['seconds']/old_status['unique_predictions']*280*1.3+300
    assert 3600<.7*free
    save('budget.json',dict(quota=quota,available_seconds=free,estimated_seconds=estimate,cap_seconds=3600))
    response=requests.post('https://www.kaggle.com/api/v1/kernels/push',headers=h,json=payload,timeout=60)
    response.raise_for_status();receipt=response.json();save('submission.json',receipt)
    assert not receipt.get('hasError') and not receipt.get('error')
    canonical='aajayagh/'+receipt['ref'].rstrip('/').split('/')[-1]
    save('status.json',dict(status='submitted',kernel=canonical,updated_utc=datetime.now(timezone.utc).isoformat()))
    print('SUBMITTED',receipt.get('kernelId'),receipt.get('versionNumber'),canonical,'estimate_seconds',round(estimate),flush=True)
if __name__=='__main__':main()
