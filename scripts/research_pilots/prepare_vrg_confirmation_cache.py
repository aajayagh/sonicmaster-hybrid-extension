"""Verify staged confirmation metadata and prepare two immutable 70-sample jobs."""
from pathlib import Path
from datetime import datetime,timezone
from collections import defaultdict
import csv,json,hashlib
R=Path('D:/SonicMaster_Reproducing');O=R/'artifacts/10_vrg_pilot';C=O/'confirmation_cache'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,x):p.write_text(json.dumps(x,indent=2),encoding='utf-8')
def main():
    locked=read(C/'confirmation_lock.json')
    assert locked['selected_coefficients_lock_sha256']==sha(O/'selection_analysis/selected_coefficients_lock.json')
    stage=C/'download_stage/vrg_stage_confirmation'
    assert read(stage/'status.json')['status']=='complete'
    assert read(stage/'status.json')['samples']==140
    records=read(stage/'manifest.json');assert records==locked['records']
    assets=read(stage/'audio_provenance.json')
    assert len(assets)==280 and len({(r['sample_id'],r['branch']) for r in assets})==280
    assert {r['sample_id'] for r in assets}=={r['id'] for r in records}
    assert all(r['frames']==1323000 for r in assets)
    bysource=defaultdict(set);id_source={r['id']:r['source_id'] for r in records}
    for row in assets:
        assert row['branch'] in ['input','clean']
        if row['branch']=='clean':bysource[id_source[row['sample_id']]].add(row['wav_sha256'])
    assert len(bysource)==20 and all(len(v)==1 for v in bysource.values())
    clean_hashes={next(iter(v)) for v in bysource.values()};assert len(clean_hashes)==20
    val_assets=read(O/'download_selection_metadata/vrg_stage_selection/audio_provenance.json')
    val_hashes={r['wav_sha256'] for r in val_assets if r['branch']=='clean'}
    with (R/'artifacts/07_run1400/evaluation/audio_inventory.csv').open(encoding='utf-8-sig',newline='') as f:
        old=list(csv.DictReader(f))
    repro_hashes={r['sha256'] for r in old if r.get('branch')=='clean' or Path(r.get('path','')).name.endswith('_clean.wav')}
    assert len(repro_hashes)==200
    assert not clean_hashes & (val_hashes|repro_hashes),'Exact clean overlap: stop before inference'
    save(C/'stage_verification.json',dict(status='metadata_verified_audio_hashes_pending_remote_preflight',
        recorded_utc=datetime.now(timezone.utc).isoformat(),samples=140,sources=20,assets=280,
        stage_manifest_sha256=sha(stage/'manifest.json'),all_record_metadata_matches=True,
        within_confirmation_unique_clean_sources=20,selection_clean_overlap=[],reproduction_clean_overlap=[],
        independence='exact hashes only; not near-duplicate detection; external exposure history incomplete'))
    template=(O/'vrg_cache_smoke.py').read_text(encoding='utf-8')
    payload0=read(O/'cache_smoke_payload.json')
    oldhash=sha(O/'download_smoke/vrg_stage/manifest.json')
    stagehash=sha(stage/'manifest.json')
    sources=sorted(bysource);batches=[]
    for i in [1,2]:
        chosen=sources[10*(i-1):10*i];ids=sorted(r['id'] for r in records if r['source_id'] in chosen)
        assert len(ids)==70
        source=template.replace("rglob('vrg_stage/status.json')","rglob('vrg_stage_confirmation/status.json')")
        source=source.replace("['samples']==28","['samples']==140")
        anchor="records=json.loads((stage/'manifest.json').read_text())";assert source.count(anchor)==1
        source=source.replace(anchor,anchor+"\n    assert len(records)==140\n    records=[r for r in records if r['id'] in BATCH_IDS]")
        source=source.replace("assert len(records)==28 and len({r['source_id'] for r in records})==4",
                              "assert len(records)==70 and len({r['source_id'] for r in records})==10")
        source=source.replace("r['split']=='val' and r['smoke']","r['split']=='test' and not r['smoke']")
        source=source.replace("for asset in json.loads((stage/'audio_provenance.json').read_text()):",
                             "for asset in json.loads((stage/'audio_provenance.json').read_text()):\n        if asset['sample_id'] not in BATCH_IDS: continue")
        source=source.replace(oldhash,stagehash).replace('/kaggle/working/vrg_cache_smoke',f'/kaggle/working/vrg_cache_confirmation_b{i}')
        source=source.replace("'audio_verified':56","'audio_verified':140").replace("samples=28,sources=4","samples=70,sources=10")
        source='BATCH_IDS='+repr(ids)+'\n'+source
        compile(source,'confirmation_cache.py','exec')
        slug=f'aajayagh/sonicmaster-vrg-confirmation-b{i}'
        payload=dict(payload0,slug=slug,newTitle=f'SonicMaster VRG Confirmation B{i}',text=source,
                     kernelDataSources=['aajayagh/sonicmaster-vrg-stage-confirmation'])
        assert payload['isPrivate']
        path=C/f'b{i}_payload.json'
        if (C/f'b{i}_submission.json').exists():
            assert read(path)==payload,'Do not modify a submitted confirmation job'
        else:save(path,payload)
        batches.append(dict(batch=i,kernel=slug,source_ids=chosen,sample_ids=ids,
            script_sha256=hashlib.sha256(source.encode()).hexdigest(),payload=str(path)))
    result=dict(confirmation_lock_sha256=sha(C/'confirmation_lock.json'),stage_manifest_sha256=stagehash,
        rule='sorted20 source IDs, two groups10, all7 variants together',batches=batches)
    if (C/'batch_lock.json').exists():assert read(C/'batch_lock.json')==result
    else:save(C/'batch_lock.json',result)
    print('CONFIRMATION2x70 PREPARED; staged metadata/exact-hash separation verified',flush=True)
if __name__=='__main__':main()
