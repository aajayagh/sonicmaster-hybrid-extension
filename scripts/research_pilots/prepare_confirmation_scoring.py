"""Build confirmation audit/scoring from preserved recipes, with a validation-only preflight."""
import os
for name in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS']:
    os.environ[name]='1'
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,ast
R=Path('D:/SonicMaster_Reproducing');O=R/'artifacts/10_vrg_pilot';S=Path(__file__).parent
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    C=O/'confirmation_cache';A=O/'confirmation_analysis';A.mkdir(exist_ok=True)
    locked=read(C/'confirmation_lock.json')
    assert locked['selected_coefficients_lock_sha256']==sha(O/'selection_analysis/selected_coefficients_lock.json')
    template=(S/'audit_vrg_validation_cache.py').read_text(encoding='utf-8')
    template=template.replace("V=O/'validation_cache';A=O/'selection_analysis'","V=O/'confirmation_cache';A=O/'confirmation_analysis'")
    template=template.replace("r['partition']=='selection'","r['partition']=='confirmation'").replace('assert len(expected)==280','assert len(expected)==140')
    old="roots=[O/'download_cache_smoke/vrg_cache_smoke']+[V/f'download_b{i}/vrg_cache_selection_b{i}' for i in [1,2,3]]"
    assert template.count(old)==1
    template=template.replace(old,"roots=[V/f'download_b{i}/vrg_cache_confirmation_b{i}' for i in [1,2]]")
    template=template.replace("reference_lock=json.loads((roots[0]/'run_lock.json').read_text())",
        "reference_lock=json.loads((O/'download_cache_smoke/vrg_cache_smoke/run_lock.json').read_text())")
    template=template.replace("O/'download_selection_metadata/vrg_stage_selection/audio_provenance.json'",
        "V/'download_stage/vrg_stage_confirmation/audio_provenance.json'")
    template=template.replace("confirmation='not_run'","confirmation='cache_only'")
    compile(template,'audit_vrg_confirmation_cache.py','exec')
    target=S/'audit_vrg_confirmation_cache.py'
    if (A/'cache_audit.json').exists():
        assert target.read_text(encoding='utf-8')==template
    else:target.write_text(template,encoding='utf-8')
    from vrg_confirmation_metrics import score_sample,BRANCHES
    records=[r for r in read(O/'manifest.json') if r['smoke']]
    fixed=sorted(records,key=lambda r:r['id'])[:2]
    index=read(O/'selection_analysis/cache_index.json')
    known={(r['sample_id'],r['branch'],r['coefficient']):r for r in read(O/'selection_analysis/grid_scores.json')}
    for rec in fixed:
        rows=score_sample(rec,index[rec['id']]['cache_path'])
        assert len(rows)==4
        for row in rows:
            assert row==known[(row['sample_id'],row['branch'],row['coefficient'])],('Recipe differs',row['sample_id'],row['branch'])
    result=dict(status='passed',recorded_utc=datetime.now(timezone.utc).isoformat(),
        known_validation_samples=[r['id'] for r in fixed],rows_verified=8,max_difference=0,
        confirmation_outcomes_used=False,branches=BRANCHES,
        metric_code_sha256=sha(S/'vrg_confirmation_metrics.py'),original_metric_sha256=sha(S/'vrg_grid_metrics.py'),
        audit_code_sha256=sha(target),confirmation_lock_sha256=sha(C/'confirmation_lock.json'))
    (A/'preflight.json').write_text(json.dumps(result,indent=2))
    print('CONFIRMATION SCORER PREFLIGHT',result,flush=True)
if __name__=='__main__':main()
