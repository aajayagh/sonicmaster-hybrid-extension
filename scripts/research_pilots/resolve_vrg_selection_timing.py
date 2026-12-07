"""Record the bounded timing review before full-selection candidate outcomes."""
from pathlib import Path
from datetime import datetime,timezone
import json,hashlib
R=Path(r'D:\\SonicMaster_Reproducing')
O=R/'artifacts/10_vrg_pilot'
A=O/'selection_analysis'

def read(p):
    return json.loads(p.read_text(encoding='utf-8'))

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

assert not (A/'grid_scores.json').exists()
assert not list((A/'score_receipts').glob('*.json'))
assert not (A/'timing_resolution.json').exists(),'Do not replace the pre-scoring decision'
audit=read(A/'cache_audit.json')
assert audit['status']=='integrity_verified_timing_review_pending'
assert audit['samples']==280 and audit['sources']==40 and audit['wav_hashes_verified']==1120 and audit['float_hashes_verified']==280
assert not audit['not_yet_audited'] and not audit['offclock_reliable_windows']
assert audit['zero_coefficient_identity_all'] and audit['blend_endpoint_identity_all']
assert not audit['cross_source_duplicate_clean_hashes']
assert set(audit['uncovered_samples'])=={'1406227_deg5','1406227_deg6','1582649_deg1'}
forensics=read(A/'timing_forensics.json')
assert forensics['audit_sha256']==sha(A/'cache_audit.json')
assert set(forensics['anomaly_ids'])==set(audit['uncovered_samples'])
assert not forensics['clean_used'] and not forensics['alignment_applied']
old=read(O/'smoke_analysis/timing_resolution.json')
assert old['technical_clock_probe_passed']
for probe in old['verified_probes']:
    assert sha(O/'download_vae_probe/vrg_vae_probe'/f'{probe["sample_id"]}_probe.npz')==probe['probe_sha256']
result=dict(recorded_utc=datetime.now(timezone.utc).isoformat(),
    allow_selection_scoring=True,retain_all280=True,allow_confirmation=False,
    original_fullband_timing_gate_passed=audit['original_fullband_timing_gate_passed'],
    uncovered_samples=audit['uncovered_samples'],technical_clock_probe_reused=True,
    cache_audit_sha256=sha(A/'cache_audit.json'),
    cache_index_sha256=sha(A/'cache_index.json'),
    forensics_sha256=sha(A/'timing_forensics.json'),
    smoke_resolution_sha256=sha(O/'smoke_analysis/timing_resolution.json'),
    amendment_sha256=sha(O/'AMENDMENT_05_SELECTION_TIMING.md'),
    decision='Exploratory exact unshifted residual/blend scoring on the full frozen selection; no alignment or sample exclusion.',
    limitations='Original correlation coverage gate remains false; no absolute latency or phase-identity claim; no confirmation opening or coefficient acceptance.',
    low_correlation_subgroup=audit['uncovered_samples'])
(A/'timing_resolution.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
