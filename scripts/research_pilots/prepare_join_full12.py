"""Merge completed smoke/batch metadata; hard-link immutable audio to avoid copies."""
from pathlib import Path
import json,hashlib,os,shutil
R=Path(r'D:\SonicMaster_Reproducing');O=R/'artifacts/09_join_pilot';dest=O/'combined12/join_smoke';dest.mkdir(parents=True,exist_ok=True)
roots=[O/'download/join_smoke',O/'download_remaining10/join_smoke']
manifest=json.loads((O/'manifest.json').read_text());expected={r['source_id'] for r in manifest};maps=[];timings=[];locks=[]
for root in roots:
    receipt=root.parent/'download_receipt.json';assert receipt.exists(),'Wait for verified download completion'
    status=json.loads((root/'status.json').read_text());assert status['status']=='complete'
    maps+=json.loads((root/'chunk_map.json').read_text());timings+=json.loads((root/'timings.json').read_text());locks.append(json.loads((root/'run_lock.json').read_text()))
    for source in list(root.glob('*.npz'))+list((root/'audio').glob('*.wav')):
        relative=source.relative_to(root);target=dest/relative;target.parent.mkdir(parents=True,exist_ok=True)
        if not target.exists() or target.stat().st_size!=source.stat().st_size:
            part=target.with_suffix(target.suffix+'.part')
            shutil.copyfile(source,part);os.replace(part,target)
assert {m['source_id'] for m in maps}==expected
assert len({(t['source_id'],t['shift']) for t in timings})==24
for k in ['code_commit','weights_sha256','vae_revision','text_revision','seed','solver','steps','guidance','precision','vae_mode']:
    assert locks[0][k]==locks[1][k],k
for sid in expected:
    for shift in [0,5]:
        ms=sorted([m for m in maps if m['source_id']==sid and m['shift']==shift],key=lambda m:m['index'])
        assert [m['index'] for m in ms]==list(range(len(ms)))
for name,data in [('chunk_map.json',maps),('timings.json',timings),('run_locks.json',locks),('status.json',dict(status='complete',sources=12,purpose='combined_inference_only',originals_preserved=True))]:
    (dest/name).write_text(json.dumps(data,indent=2))
print('COMBINED sources',len(expected),'chunks',len(maps),'schedules',len(timings))
