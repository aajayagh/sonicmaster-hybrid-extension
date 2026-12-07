from pathlib import Path
from datetime import datetime,timezone
import json,requests
R=Path(r'D:\SonicMaster_Reproducing');O=R/'artifacts/10_vrg_pilot';V=O/'validation_cache'
lock=json.loads((V/'batch_lock.json').read_text())
headers={'Authorization':'Bearer '+Path(r'C:\Users\ADMIN\.kaggle\access_token.txt').read_text().strip()}
q=requests.get('https://www.kaggle.com/api/v1/kernels/quota',headers=headers,timeout=30);q.raise_for_status();quota=q.json();g=quota['gpuQuota']
available=g['totalTimeAllowed']['seconds']-g['timeUsed']['seconds']-g.get('timeReserved',{}).get('seconds',0)
smoke=json.loads((O/'smoke_analysis/cache_audit.json').read_text());estimate=smoke['total_inference_seconds']/28*84*1.3+600
assert 3*estimate<=.7*available and available>=10800
(V/'budget.json').write_text(json.dumps(dict(created_utc=datetime.now(timezone.utc).isoformat(),quota=quota,available_seconds=available,estimated_per_batch_seconds=estimate,estimated_total_seconds=3*estimate,cap_per_batch_seconds=3600),indent=2))
for batch in lock['batches']:
    receipt=V/f'b{batch["batch"]}_submission.json'
    if receipt.exists():
        old=json.loads(receipt.read_text());assert not old.get('hasError') and not old.get('error'),'Prior rejection needs review'
        print('ALREADY SUBMITTED',batch['kernel']);continue
    payload=json.loads(Path(batch['payload']).read_text())
    r=requests.post('https://www.kaggle.com/api/v1/kernels/push',headers=headers,json=payload,timeout=90);r.raise_for_status();result=r.json()
    receipt.write_text(json.dumps(result,indent=2));print(json.dumps(result),flush=True)
    assert not result.get('error') and not result.get('hasError'),'Submission refused; do not retry blindly'
(V/'status.json').write_text(json.dumps(dict(status='submitted',samples_new=252,sources_new=36,samples_reused=28,confirmation='not_run',candidate_scoring='pending_cache_audit',batch_count=3),indent=2))
