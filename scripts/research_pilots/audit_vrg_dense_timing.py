"""Fixed dense timing coverage under AMENDMENT_02; never overwrite the first audit."""
from pathlib import Path
from datetime import datetime, timezone
import json, hashlib
import numpy as np
from scipy.signal import correlate, correlation_lags

O = Path(r'D:\SonicMaster_Reproducing\artifacts\10_vrg_pilot')
A = O / 'smoke_analysis'
D = O / 'download_cache_smoke/vrg_cache_smoke'
amendment = O / 'AMENDMENT_02_DENSE_TIMING.md'
assert amendment.exists()
assert not (A / 'grid_scores.json').exists(), 'Amendment must precede candidate scoring'
original = json.loads((A / 'cache_audit.json').read_text())
records = json.loads((D / 'manifest.json').read_text())
rows = []
sr = 44100
for rec in records:
    sid = rec['id']
    with np.load(D / 'float_cache' / f'{sid}.npz') as z:
        x = z['input'].mean(1).astype('float64')
        y = z['vae'].mean(1).astype('float64')
    for offset in range(27):
        start, end = offset * sr, (offset + 3) * sr
        assert end <= len(x)
        u, v = x[start:end].copy(), y[start:end].copy()
        u -= u.mean(); v -= v.mean()
        cc = correlate(v, u, method='fft')
        lags = correlation_lags(len(v), len(u))
        valid = np.flatnonzero(abs(lags) <= 4410)
        k = valid[np.argmax(cc[valid])]
        rho = float(cc[k] / (np.sqrt(np.sum(u*u)*np.sum(v*v)) + 1e-20))
        rms = float(np.sqrt(np.mean(u*u)))
        rows.append(dict(sample_id=sid,offset_seconds=offset,lag_samples=int(lags[k]),correlation=rho,input_rms=rms,reliable=bool(rho >= .5 and rms > 1e-4)))
    sample_rows = [r for r in rows if r['sample_id'] == sid]
    print(sid, 'reliable windows', sum(r['reliable'] for r in sample_rows), flush=True)
reliable = [r for r in rows if r['reliable']]
missing = sorted({r['id'] for r in records} - {r['sample_id'] for r in reliable})
offclock = [r for r in reliable if abs(r['lag_samples']) > 10]
result = dict(recorded_utc=datetime.now(timezone.utc).isoformat(), amendment_sha256=hashlib.sha256(amendment.read_bytes()).hexdigest(), original_timing_gate_passed=original['timing_gate_passed'], samples=len(records), windows=len(rows), reliable_windows=len(reliable), reliable_lag_range_samples=[min(r['lag_samples'] for r in reliable), max(r['lag_samples'] for r in reliable)], uncovered_samples=missing, offclock_reliable_windows=offclock, expanded_timing_gate_passed=not missing and not offclock, candidate_scoring='not_run', limitations='Expanded coverage after initial failure, exploratory; no sample-exact reconstruction claim; no coefficient selection.')
(A / 'dense_timing_windows.json').write_text(json.dumps(rows,indent=2))
(A / 'dense_timing_audit.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
