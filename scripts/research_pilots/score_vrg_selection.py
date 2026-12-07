"""Score the complete selection only after a separately recorded timing decision."""
import os
for name in ['OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS']:
    os.environ[name] = '1'
from pathlib import Path
from datetime import datetime, timezone
from concurrent.futures import ProcessPoolExecutor, as_completed
import argparse
import hashlib
import importlib.metadata
import json
import time
from vrg_grid_metrics import ROOT, BRANCHES, score_sample

O = ROOT/'artifacts/10_vrg_pilot'
A = O/'selection_analysis'

def read(p):
    return json.loads(p.read_text(encoding='utf-8'))

def sha(p):
    h = hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024), b''):
            h.update(block)
    return h.hexdigest()

def save(p, value):
    p.parent.mkdir(parents=True, exist_ok=True)
    temp = p.with_suffix('.part')
    temp.write_text(json.dumps(value, indent=2, allow_nan=False), encoding='utf-8')
    os.replace(temp, p)

def work(item):
    rec, index, signature = item
    receipt = A/'score_receipts'/f'{rec["id"]}.json'
    if receipt.exists():
        prior = read(receipt)
        assert prior['recipe_signature'] == signature and prior['float_sha256'] == index['float_sha256'], 'Stale receipt requires explicit review'
        assert len(prior['rows']) == 13
        return prior['rows'], True
    assert sha(Path(index['cache_path'])) == index['float_sha256']
    start = time.monotonic()
    rows = score_sample(rec, index['cache_path'])
    save(receipt, dict(recipe_signature=signature, float_sha256=index['float_sha256'],
                       seconds=time.monotonic()-start, rows=rows))
    return rows, False

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--workers', type=int, default=4)
    args = parser.parse_args()
    assert 1 <= args.workers <= 4
    audit = read(A/'cache_audit.json')
    resolution = read(A/'timing_resolution.json')
    assert audit['samples'] == 280 and audit['zero_coefficient_identity_all']
    assert resolution['allow_selection_scoring'] and resolution['cache_audit_sha256'] == sha(A/'cache_audit.json')
    assert resolution['retain_all280'] and not resolution['allow_confirmation']
    assert read(ROOT/'artifacts/09_join_pilot/analysis_full12/pilot_decision.json')['allow_vrg']
    preflight = read(O/'scoring_preflight/verification.json')
    assert preflight['status'] == 'passed'
    records = [r for r in read(O/'manifest.json') if r['partition'] == 'selection']
    index = read(A/'cache_index.json')
    assert len(records) == 280 and len({r['source_id'] for r in records}) == 40
    assert set(index) == {r['id'] for r in records}
    for r in records:
        assert sum(t['source_id'] == r['source_id'] for t in records) == 7
    scripts = Path(__file__).parent
    paths = [Path(__file__), scripts/'vrg_grid_metrics.py',
             ROOT/'artifacts/05_audit_v2/run_audit.py',
             ROOT/'artifacts/05_audit_v2/evaluate_control_multiple_degs_mass.py',
             ROOT/'artifacts/05_audit_v2/extract_kl_ssim_mass.py',
             O/'SCORING_PROTOCOL_V1.md', O/'SELECTION_IMPLEMENTATION_LOCK.md']
    assert preflight['metric_code_sha256'] == sha(scripts/'vrg_grid_metrics.py')
    recipe = dict(files={str(p):sha(p) for p in paths},
                  versions={p:importlib.metadata.version(p) for p in ['numpy','scipy','librosa','soundfile','scikit-image']},
                  timing_resolution_sha256=sha(A/'timing_resolution.json'),
                  cache_index_sha256=sha(A/'cache_index.json'))
    signature = hashlib.sha256(json.dumps(recipe, sort_keys=True).encode()).hexdigest()
    lock = A/'scoring_lock.json'
    if lock.exists():
        assert read(lock)['recipe_signature'] == signature
    else:
        save(lock, dict(recorded_utc=datetime.now(timezone.utc).isoformat(), recipe_signature=signature, recipe=recipe,
                        samples=280, sources=40, branches=BRANCHES, reused_scores=0,
                        original_smoke_scores='preserved; all280 rescored with unchanged metric recipe'))
    status = dict(status='running', samples=280, sources=40, rows_expected=3640,
                  completed_samples=0, coefficient_selected=False, PQ='not_run', confirmation='not_run')
    save(A/'grid_status.json', status)
    rows = []
    try:
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            futures = [pool.submit(work, (rec, index[rec['id']], signature)) for rec in records]
            for future in as_completed(futures):
                scored, reused = future.result()
                rows.extend(scored)
                status.update(completed_samples=len(rows)//13, updated_utc=datetime.now(timezone.utc).isoformat())
                save(A/'grid_status.json', status)
                print('SELECTION GRID', len(rows)//13, '/280', scored[0]['sample_id'], 'resumed' if reused else 'scored', flush=True)
        rank = {pair:i for i,pair in enumerate(BRANCHES)}
        rows.sort(key=lambda r:(r['sample_id'], rank[(r['branch'],r['coefficient'])]))
        assert len(rows) == len({(r['sample_id'],r['branch'],r['coefficient']) for r in rows}) == 3640
        save(A/'grid_scores.json', rows)
        status.update(status='complete', completed_samples=280, rows=3640, candidate_acceptance='not_decided_PQ_pending')
        save(A/'grid_status.json', status)
        print('SELECTION CPU COMPLETE; guards and PQ still required', flush=True)
    except Exception as exc:
        status.update(status='failed', error_type=type(exc).__name__, error=str(exc))
        save(A/'grid_status.json', status)
        raise

if __name__ == '__main__':
    main()
