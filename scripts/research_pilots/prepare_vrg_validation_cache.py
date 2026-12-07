from pathlib import Path
from datetime import datetime,timezone
import json,hashlib
R=Path(r'D:\SonicMaster_Reproducing');O=R/'artifacts/10_vrg_pilot';V=O/'validation_cache';V.mkdir(exist_ok=True)
assert json.loads((O/'smoke_analysis/grid_status.json').read_text())['status']=='complete'
assert json.loads((O/'smoke_analysis/timing_resolution.json').read_text())['technical_clock_probe_passed']
records=json.loads((O/'manifest.json').read_text(encoding='utf-8'))
selection=[r for r in records if r['partition']=='selection'];remaining=[r for r in selection if not r['smoke']]
assert len(selection)==280 and len(remaining)==252
sources=sorted({r['source_id'] for r in remaining});assert len(sources)==36
stage_hash=hashlib.sha256((O/'download_selection_metadata/vrg_stage_selection/manifest.json').read_bytes()).hexdigest()
old_hash=hashlib.sha256((O/'download_smoke/vrg_stage/manifest.json').read_bytes()).hexdigest()
template=(O/'vrg_cache_smoke.py').read_text();payload0=json.loads((O/'cache_smoke_payload.json').read_text());batches=[]
for i in range(3):
    number=i+1;sids=sources[12*i:12*(i+1)];ids=sorted(r['id'] for r in remaining if r['source_id'] in sids);assert len(ids)==84
    outname=f'vrg_cache_selection_b{number}'
    src=template.replace("rglob('vrg_stage/status.json')","rglob('vrg_stage_selection/status.json')").replace("['samples']==28","['samples']==280")
    anchor="records=json.loads((stage/'manifest.json').read_text())";assert anchor in src
    src=src.replace(anchor,anchor+"\n    assert len(records)==280\n    records=[r for r in records if r['id'] in BATCH_IDS]")
    src=src.replace("assert len(records)==28 and len({r['source_id'] for r in records})==4","assert len(records)==84 and len({r['source_id'] for r in records})==12")
    src=src.replace("r['split']=='val' and r['smoke']","r['split']=='val' and not r['smoke']")
    src=src.replace("for asset in json.loads((stage/'audio_provenance.json').read_text()):","for asset in json.loads((stage/'audio_provenance.json').read_text()):\n        if asset['sample_id'] not in BATCH_IDS: continue")
    src=src.replace(old_hash,stage_hash).replace('/kaggle/working/vrg_cache_smoke','/kaggle/working/'+outname)
    src=src.replace("'audio_verified':56","'audio_verified':168").replace("samples=28,sources=4","samples=84,sources=12")
    src='BATCH_IDS='+repr(ids)+'\n'+src;compile(src,outname+'.py','exec')
    slug=f'aajayagh/sonicmaster-vrg-validation-b{number}'
    payload=dict(payload0,slug=slug,newTitle=f'SonicMaster VRG Validation B{number}',text=src,kernelDataSources=['aajayagh/sonicmaster-vrg-stage-selection'])
    p=V/f'b{number}_payload.json';p.write_text(json.dumps(payload))
    batches.append(dict(batch=number,kernel=slug,source_ids=sids,sample_ids=ids,samples=84,sources=12,payload=str(p),script_sha256=hashlib.sha256(src.encode()).hexdigest()))
assert len({sid for b in batches for sid in b['sample_ids']})==252
(V/'batch_lock.json').write_text(json.dumps(dict(created_utc=datetime.now(timezone.utc).isoformat(),selection_manifest_sha256=hashlib.sha256((O/'manifest.json').read_bytes()).hexdigest(),stage_manifest_sha256=stage_hash,rule='remaining source IDs sorted; three groups12; all7 variants together',batches=batches),indent=2))
print('PREPARED3 batches84 each; reuse28 smoke')
