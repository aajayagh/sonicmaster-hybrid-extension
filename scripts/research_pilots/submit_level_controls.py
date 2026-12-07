"""Validate frozen controls, check budget and submit a private PQ-only notebook."""
from pathlib import Path
from datetime import datetime,timezone
import json,ast,hashlib,requests
R=Path(r'D:\SonicMaster_Reproducing');O=R/'artifacts/11_level_export_controls';S=R/'scripts/research_pilots'
assert not (O/'submission.json').exists(),'Do not submit the same job again'
lock=json.loads((O/'gain_lock.json').read_text())
old=json.loads((R/'artifacts/09_join_pilot/pq_payload.json').read_text())
expected=None
for node in ast.parse(old['text']).body:
    if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='EXPECTED_HASHES' for t in node.targets):expected=ast.literal_eval(node.value)
assert len(expected)==324
recipe=(S/'level_control_recipe.py').read_text()
config={k:lock[k] for k in ['protocol_sha256','sample_rate','sources','streams','expected_windows','common_gain','target_lufs','gains']}
config.update(shared_recipe_sha256=hashlib.sha256(recipe.encode()).hexdigest(),arms=['clean_common','input_common','sm_common','sm_clip_common','clean_target','input_target','vae_target','sm_target'])
prefix='EXPECTED_HASHES='+repr(expected)+'\nGAIN_LOCK='+repr(config)+'\nRECIPE_SHA256='+repr(config['shared_recipe_sha256'])+'\n'
script=prefix+(S/'level_export_pq.py').read_text().replace('# SHARED_RECIPE',recipe)
compile(script,'level_export_pq.py','exec')
payload={k:v for k,v in old.items() if k!='text'}
payload.update(slug='aajayagh/sonicmaster-level-export-controls',newTitle='SonicMaster Level Export Controls',text=script)
(O/'payload.json').write_text(json.dumps(payload))
h={'Authorization':'Bearer '+Path(r'C:\Users\ADMIN\.kaggle\access_token.txt').read_text().strip()}
q=requests.get('https://www.kaggle.com/api/v1/kernels/quota',headers=h,timeout=30);q.raise_for_status();quota=q.json()['gpuQuota']
available=quota['totalTimeAllowed']['seconds']-quota['timeUsed']['seconds']-quota.get('timeReserved',{}).get('seconds',0)
estimated=532.534*(816/612)*1.3+300
assert estimated<.7*available and available>=3600
(O/'budget.json').write_text(json.dumps(dict(recorded_utc=datetime.now(timezone.utc).isoformat(),quota=quota,available_seconds=available,estimated_seconds=estimated,script_cap_seconds=3600,previous_612_windows_seconds=532.534),indent=2))
res=requests.post('https://www.kaggle.com/api/v1/kernels/push',headers=h,json=payload,timeout=90);res.raise_for_status();d=res.json()
(O/'submission.json').write_text(json.dumps(d,indent=2));print(json.dumps(d))
assert not d.get('error') and not d.get('hasError')
(O/'status.json').write_text(json.dumps(dict(status='submitted',kernel='aajayagh/sonicmaster-level-export-controls',sources=12,streams=96,expected_windows=816),indent=2))
