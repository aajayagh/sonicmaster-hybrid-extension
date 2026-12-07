"""Regression of the refactored recipe on prior smoke, plus guard-boundary controls."""
import os
for name in ['OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS']:
    os.environ[name] = '1'
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import numpy as np
from vrg_grid_metrics import ROOT, METRICS, ctrl, score_sample
from vrg_guard_rules import cpu_guards

O = ROOT/'artifacts/10_vrg_pilot'
A = O/'scoring_preflight'

def main():
    A.mkdir(exist_ok=True)
    manifest = json.loads((O/'download_cache_smoke/vrg_cache_smoke/manifest.json').read_text())
    original = json.loads((O/'smoke_analysis/grid_scores.json').read_text())
    # A fixed ordinary smoke item and the previously recorded low-correlation item.
    ids = [sorted(r['id'] for r in manifest)[0], '1406227_deg5']
    checked = []
    for sid in ids:
        rec = next(r for r in manifest if r['id'] == sid)
        rows = score_sample(rec, O/'download_cache_smoke/vrg_cache_smoke/float_cache'/f'{sid}.npz')
        errors = []
        for row in rows:
            old = next(r for r in original if r['sample_id'] == sid and r['branch'] == row['branch'] and r['coefficient'] == row['coefficient'])
            for metric in METRICS+['raw_peak']:
                error = abs(row[metric]-old[metric])
                assert error < 1e-8, (sid, row['branch'], metric, error)
                errors.append(error)
            assert set(row['target_errors']) == set(old['target_errors'])
            for attr, value in row['target_errors'].items():
                assert abs(value-old['target_errors'][attr]) < 1e-8
            if 'clip_power1_x1000' in old:
                assert abs(row['clip_power1_x1000']-old['clip_power1_x1000']) < 1e-8
        checked.append(dict(sample_id=sid, branches=len(rows), max_metric_abs_difference=max(errors)))
        print('SMOKE REGRESSION', sid, checked[-1], flush=True)
    t = np.arange(2*44100)/44100
    x = .15*np.sin(2*np.pi*440*t)*(1+.4*np.sin(2*np.pi*3*t))+.02*np.sin(2*np.pi*7000*t)
    stereo = np.stack([x,.8*x], axis=1)
    attrs = ['clarity','boom','airy','bright','dark','mud','warm','vocal','mic','xband','comp','punch','small','big','mix','real','clip','volume','stereo']
    vals = ctrl['evaluate_sample'](x,x,x,attrs,stereo,stereo,stereo)
    assert set(vals) == set(attrs)
    for attr, v in vals.items():
        key = 'cosine_abs_error_after' if attr in ['mic','xband'] else 'msd_abs_error_after' if attr in ['small','big','mix','real'] else 'abs_error_after'
        assert abs(v[key]) < 1e-8
    def a(name, delta, den=1., n=10, sources=5):
        return dict(attribute=name,n=n,sources=sources,input_mean_error=den,baseline_mean_error=0.,candidate_mean_error=delta)
    assert cpu_guards(.01,.001,[a('volume',.02)])['cpu_pass']
    assert not cpu_guards(.0099,0,[a('volume',0)])['cpu_pass']
    assert not cpu_guards(.02,.00101,[a('volume',0)])['cpu_pass']
    assert not cpu_guards(.02,0,[a('volume',0,den=1e-6)])['cpu_pass']
    # Improvements in another attribute must never cancel deterioration.
    assert not cpu_guards(.02,0,[a('volume',.06),a('warm',-.2)])['cpu_pass']
    assert cpu_guards(.02,0,[a('volume',.01),a('clip',1000)])['cpu_pass']
    small = cpu_guards(.02,0,[a('warm',.06,n=9),a('volume',0),a('dark',0),a('airy',0)])
    assert small['cpu_pass'] and small['underrepresented_attributes'] == ['warm']
    result = dict(status='passed',recorded_utc=datetime.now(timezone.utc).isoformat(),
                  metric_code_sha256=hashlib.sha256((Path(__file__).parent/'vrg_grid_metrics.py').read_bytes()).hexdigest(),
                  guard_code_sha256=hashlib.sha256((Path(__file__).parent/'vrg_guard_rules.py').read_bytes()).hexdigest(),
                  smoke_regression=checked,identity_all19=True,
                  guards='inclusive boundaries; unresolved denominators; no cancellation; clip exclusion; subgroup minimum',
                  new_selection_samples_scored=0)
    (A/'verification.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print('SCORING PREFLIGHT PASSED', flush=True)

if __name__ == '__main__':
    main()
