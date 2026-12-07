"""Run under the Kaggle-matching NumPy/SoundFile environment; no model or scoring."""
from pathlib import Path
from datetime import datetime,timezone
import ast,hashlib,io,json
import numpy as np
import soundfile as sf
R=Path(r'D:\\SonicMaster_Reproducing')
O=R/'artifacts/10_vrg_pilot'
source=(R/'scripts/research_pilots/vrg_selection_pq.py').read_text()
tree=ast.parse(source)
functions=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ['encoded','audio']]
ns=dict(np=np,sf=sf,io=io)
exec(compile(ast.Module(body=functions,type_ignores=[]),'remote_pq_export_functions','exec'),ns)
checks=[]
for sid in ['1376081_deg1','1406227_deg5']:
    reference=json.loads((O/'selection_analysis/score_receipts'/f'{sid}.json').read_text())['rows']
    with np.load(O/'download_cache_smoke/vrg_cache_smoke/float_cache'/f'{sid}.npz') as archive:
        z={key:archive[key] for key in ['clean','input','vae','sonicmaster']}
    for row in reference:
        raw=ns['audio'](z,row['branch'],row['coefficient'])
        actual=hashlib.sha256(ns['encoded'](raw)).hexdigest()
        assert actual==row['pcm_sha256'],(sid,row['branch'],row['coefficient'])
    checks.append(dict(sample_id=sid,matched_PCM_hashes=len(reference)))
    print('PQ EXPORT HASHES MATCH',sid,len(reference),flush=True)
result=dict(status='passed',recorded_utc=datetime.now(timezone.utc).isoformat(),
    numpy=np.__version__,soundfile=sf.__version__,checks=checks,
    remote_script_sha256=hashlib.sha256(source.encode()).hexdigest(),
    tested='Exact remote export function bodies under NumPy1.26 vs CPU scorer NumPy2.4; all13 branches on two fixed smoke samples')
(O/'pq_preparation/export_compatibility.json').write_text(json.dumps(result,indent=2))
