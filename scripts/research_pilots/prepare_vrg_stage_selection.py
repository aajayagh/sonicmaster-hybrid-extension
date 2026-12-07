from pathlib import Path
import ast,json
R=Path(r'D:\SonicMaster_Reproducing');O=R/'artifacts/10_vrg_pilot'
records=[r for r in json.loads((O/'manifest.json').read_text(encoding='utf-8')) if r['partition']=='selection']
index=json.loads((O/'selection_audio_index.json').read_text());smoke={r['id'] for r in records if r['smoke']}
assert len(records)==280 and len(smoke)==28 and len({r['source_id'] for r in records})==40
src=(O/'stage_smoke.py').read_text(encoding='utf-8');lines=src.splitlines(True)
replacements={'RECORDS':records,'INDEX':[r for r in index if r['sample_id'] not in smoke]}
nodes=[n for n in ast.parse(src).body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id in replacements]
for n in sorted(nodes,key=lambda n:n.lineno,reverse=True):lines[n.lineno-1:n.end_lineno]=[n.targets[0].id+'='+repr(replacements[n.targets[0].id])+'\n']
src=''.join(lines).replace('/kaggle/working/vrg_stage','/kaggle/working/vrg_stage_selection')
anchor="lookup={x['sample_id']:x['parquet'] for x in INDEX};targets={x['id'] for x in RECORDS};found=set();assets=[]"
reuse="""
import shutil
stages=list(Path('/kaggle/input').rglob('vrg_stage/status.json'))
assert len(stages)==1,'Expected committed smoke staging'
stage=stages[0].parent
assert json.loads(stages[0].read_text())['samples']==28
for item in json.loads((stage/'audio_provenance.json').read_text()):
 source=stage/'audio'/f"{item['sample_id']}_{item['branch']}.wav"
 assert hashlib.sha256(source.read_bytes()).hexdigest()==item['wav_sha256']
 shutil.copyfile(source,OUT/'audio'/source.name);assets.append(item);found.add(item['sample_id'])
assert len(found)==28 and found<=targets
"""
assert anchor in src;src=src.replace(anchor,anchor+'\n'+reuse).replace("list(targets))","list(targets-found))").replace('VRG validation smoke staging only','VRG validation selection staging; 28 smoke pairs reused')
compile(src,'stage_selection.py','exec');(O/'stage_selection.py').write_text(src,encoding='utf-8')
payload=dict(slug='aajayagh/sonicmaster-vrg-stage-selection',newTitle='SonicMaster VRG Stage Selection',text=src,language='python',kernelType='script',isPrivate=True,enableGpu=False,enableInternet=True,datasetDataSources=[],kernelDataSources=['aajayagh/sonicmaster-vrg-stage-smoke'])
(O/'stage_selection_payload.json').write_text(json.dumps(payload),encoding='utf-8')
print('Prepared 280 validation pairs: reuse28, fetch252; parquet shards',len({r['parquet'] for r in replacements['INDEX']}))
