"""One-shot evaluation of the frozen blend and controls; no confirmation grid search."""
import os
for name in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS']:
    os.environ[name]='1'
from pathlib import Path
from datetime import datetime,timezone
from concurrent.futures import ProcessPoolExecutor,as_completed
import json,hashlib,time,importlib.metadata,subprocess,sys
from vrg_confirmation_metrics import score_sample,BRANCHES
R=Path('D:/SonicMaster_Reproducing');O=R/'artifacts/10_vrg_pilot';A=O/'confirmation_analysis';C=O/'confirmation_cache';S=Path(__file__).parent
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,x):
    p.parent.mkdir(parents=True,exist_ok=True);t=p.with_suffix('.part')
    t.write_text(json.dumps(x,indent=2,allow_nan=False));os.replace(t,p)
def work(item):
    rec,index,signature=item;path=A/'score_receipts'/f"{rec['id']}.json"
    if path.exists():
        old=read(path);assert old['recipe_signature']==signature and old['float_sha256']==index['float_sha256']
        assert len(old['rows'])==4;return old['rows']
    assert sha(Path(index['cache_path']))==index['float_sha256']
    tick=time.monotonic();rows=score_sample(rec,index['cache_path'])
    save(path,dict(recipe_signature=signature,float_sha256=index['float_sha256'],seconds=time.monotonic()-tick,rows=rows))
    return rows
def main():
    locked=read(C/'confirmation_lock.json');preflight=read(A/'preflight.json');audit=read(A/'cache_audit.json')
    assert locked['selected_coefficients_lock_sha256']==sha(O/'selection_analysis/selected_coefficients_lock.json')
    assert preflight['status']=='passed' and preflight['metric_code_sha256']==sha(S/'vrg_confirmation_metrics.py')
    assert preflight['original_metric_sha256']==sha(S/'vrg_grid_metrics.py')
    assert audit['samples']==140 and audit['sources']==20 and audit['wav_hashes_verified']==560 and audit['float_hashes_verified']==140
    assert not audit['not_yet_audited'] and not audit['offclock_reliable_windows'] and not audit['cross_source_duplicate_clean_hashes']
    assert audit['zero_coefficient_identity_all'] and audit['blend_endpoint_identity_all']
    assert not read(C/'stage_verification.json')['selection_clean_overlap']
    if audit['uncovered_samples']:
        if not (A/'timing_forensics.json').exists():
            subprocess.run([sys.executable,str(S/'diagnose_confirmation_timing.py')],check=True)
        forensic=read(A/'timing_forensics.json')
        assert forensic['audit_sha256']==sha(A/'cache_audit.json') and not forensic['clean_used'] and not forensic['alignment_applied']
    cache_state=read(C/'status.json')
    cache_state.update(status='complete_verified',cache_audit_sha256=sha(A/'cache_audit.json'),
                       candidate_scoring='starting_locked_confirmation')
    save(C/'status.json',cache_state)
    # Predetermined technical resolution; no exclusion, shift or coefficient adjustment.
    resolution=dict(allow_confirmation_scoring=True,retain_all140=True,
        original_timing_gate_passed=audit['original_fullband_timing_gate_passed'],
        low_correlation_subgroup=audit['uncovered_samples'],cache_audit_sha256=sha(A/'cache_audit.json'),
        confirmation_lock_sha256=sha(C/'confirmation_lock.json'),amendment_sha256=sha(O/'AMENDMENT_06_CONFIRMATION.md'),
        decision='Unshifted exploratory locked blend/control scoring; original timing gate preserved; no residual accepted.')
    if (A/'timing_resolution.json').exists():assert read(A/'timing_resolution.json')==resolution
    else:
        assert not list((A/'score_receipts').glob('*.json'))
        save(A/'timing_resolution.json',resolution)
    recipe=dict(files={str(p):sha(p) for p in [Path(__file__),S/'vrg_confirmation_metrics.py',S/'vrg_grid_metrics.py',
        C/'confirmation_lock.json',A/'timing_resolution.json',A/'cache_index.json']},
        versions={p:importlib.metadata.version(p) for p in ['numpy','scipy','librosa','soundfile','scikit-image']})
    signature=hashlib.sha256(json.dumps(recipe,sort_keys=True).encode()).hexdigest()
    if (A/'scoring_lock.json').exists():assert read(A/'scoring_lock.json')['recipe_signature']==signature
    else:save(A/'scoring_lock.json',dict(recorded_utc=datetime.now(timezone.utc).isoformat(),recipe_signature=signature,recipe=recipe,branches=BRANCHES))
    index=read(A/'cache_index.json');records=locked['records'];assert set(index)=={r['id'] for r in records}
    state=dict(status='running',samples=140,sources=20,rows_expected=560,completed_samples=0,PQ='pending',retuning=False)
    save(A/'status.json',state);rows=[]
    try:
        with ProcessPoolExecutor(max_workers=4) as pool:
            futures=[pool.submit(work,(rec,index[rec['id']],signature)) for rec in records]
            for future in as_completed(futures):
                rows.extend(future.result());state['completed_samples']=len(rows)//4
                save(A/'status.json',state);print('CONFIRMATION CPU',len(rows)//4,'/140',flush=True)
        rank={b:i for i,b in enumerate(BRANCHES)};rows.sort(key=lambda r:(r['sample_id'],rank[(r['branch'],r['coefficient'])]))
        assert len(rows)==len({(r['sample_id'],r['branch'],r['coefficient']) for r in rows})==560
        save(A/'scores.json',rows);state.update(status='cpu_complete',rows=560,PQ='pending')
        save(A/'status.json',state)
    except Exception as e:
        state.update(status='failed',error_type=type(e).__name__);save(A/'status.json',state);raise
if __name__=='__main__':main()
