"""Verify instrumented probe arrays and record a limited exploratory smoke decision."""
from pathlib import Path
from datetime import datetime,timezone
import json,hashlib
import numpy as np
R=Path(r'D:\SonicMaster_Reproducing');O=R/'artifacts/10_vrg_pilot';A=O/'smoke_analysis';D=O/'download_cache_smoke/vrg_cache_smoke';P=O/'download_vae_probe/vrg_vae_probe'
assert not (A/'grid_scores.json').exists(),'Resolve before candidate scores'
assert not any((A/'score_receipts').glob('*.json')) if (A/'score_receipts').exists() else True
rows=json.loads((P/'results.json').read_text());env=json.loads((P/'environment.json').read_text())
amendment=O/'AMENDMENT_03_CLOCK_PROBE.md'
assert env['amendment_sha256']==hashlib.sha256(amendment.read_bytes()).hexdigest()
assert json.loads((P/'status.json').read_text())['status']=='complete' and len(rows)==4
hop=env['hop_samples'];verified=[]
for row in rows:
    sid=row['sample_id'];path=P/f'{sid}_probe.npz'
    assert hashlib.sha256(path.read_bytes()).hexdigest()==row['probe_sha256']
    cache=D/'float_cache'/f'{sid}.npz'
    assert hashlib.sha256(cache.read_bytes()).hexdigest()==row['cache_sha256']
    assert hashlib.sha256((D/'audio'/f'{sid}_input.wav').read_bytes()).hexdigest()==row['input_sha256']
    with np.load(path) as z, np.load(cache) as old:
        repeat=z['repeat'];n=len(repeat);margin=44100
        assert all(np.isfinite(z[k]).all() for k in z.files)
        error=float(np.sqrt(np.sum((repeat.astype('float64')-old['vae'])**2)/np.sum(old['vae'].astype('float64')**2)))
        assert abs(error-row['repeat_vs_cache']['relative_rms_error'])<1e-12
        assert row['repeat_vs_cache']['relative_rms_error']<=1e-4 and row['repeat_vs_cache']['correlation']>=.99999
        for key in ['positive_hop','negative_hop']:
            assert row[key]['correlation']>=.999 and row[key]['relative_rms_error']<=.05
        assert np.array_equal(z['tf32_off'],repeat)
        assert np.array_equal(z['positive_hop'][margin+hop:n-margin],repeat[margin:n-margin-hop])
        assert np.array_equal(z['negative_hop'][margin:n-margin-hop],repeat[margin+hop:n-margin])
    verified.append(dict(sample_id=sid,probe_sha256=row['probe_sha256'],repeat_relative_rms_error=error,known_hop_exact_identity=True,tf32_off_identical=True))
resolution=dict(recorded_utc=datetime.now(timezone.utc).isoformat(),amendment_sha256=env['amendment_sha256'],original_correlation_gate_passed=False,dense_correlation_gate_passed=False,technical_clock_probe_passed=True,allow_smoke_scoring=True,allow_remaining252_inference=False,allow_confirmation=False,cohort='all28 smoke samples retained',audio='original unshifted float caches; no replacement, gain fit or signal alignment',decision='Exploratory unshifted smoke comparison permitted after code/provenance audit and independent VAE clock probe; low waveform correlation remains a diagnostic subgroup.',limitations='Known-hop equivariance alone does not prove absolute sample-zero latency or input/VAE phase identity. Combined with code clock mapping and observed near-zero input/VAE peaks it supports a diagnostic test, not unrestricted alignment claims. No clean-based shift fitting. Two low-correlation samples remain visible; no coefficient selection on smoke.',verified_probes=verified)
(A/'timing_resolution.json').write_text(json.dumps(resolution,indent=2))
print(json.dumps(resolution,indent=2))
