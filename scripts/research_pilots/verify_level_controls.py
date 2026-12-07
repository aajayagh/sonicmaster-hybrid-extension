"""Verify new PQ outputs against independent local PCM hashes and frozen gains."""
from pathlib import Path
from datetime import datetime,timezone
import json,hashlib
import numpy as np
R=Path(r'D:\SonicMaster_Reproducing');O=R/'artifacts/11_level_export_controls';A=O/'analysis';P=O/'download/level_export_controls'
def read(p):return json.loads(p.read_text())
status=read(P/'status.json');assert status['status']=='complete'
lock=read(O/'gain_lock.json');protocol=read(P/'protocol.json')
assert protocol['gains']==lock['gains'] and protocol['protocol_sha256']==lock['protocol_sha256']
assert hashlib.sha256((O/'PROTOCOL.md').read_bytes()).hexdigest()==lock['protocol_sha256']
rows=read(P/'window_scores.json');local=read(A/'local_window_hashes.json');songs=read(P/'per_song.json');measured=read(A/'local_measurements.json');exports=read(P/'export_diagnostics.json')
key=lambda r:(r['source_id'],r['arm'],r['start_seconds'])
lookup={key(r):r for r in local}
assert len(lookup)==len(rows)==len(local)==status['windows']==816
assert len({key(r) for r in rows})==816 and len(songs)==len(exports)==len(measured)==96
for row in rows:
    l=lookup[key(row)];assert l['pcm_window_sha256']==row['pcm_window_sha256'],key(row)
    assert abs(l['valid_seconds']-row['valid_seconds'])<1e-9
    assert abs(row['valid_seconds']+row['padded_seconds']-30)<1e-9
    assert all(np.isfinite(v) for v in row['scores'].values())
assert hashlib.sha256((P/'current_window.wav').read_bytes()).hexdigest()==rows[-1]['pcm_window_sha256']
for ss in songs:
    k=(ss['source_id'],ss['arm'])
    rr=sorted([r for r in rows if (r['source_id'],r['arm'])==k],key=lambda r:r['start_seconds'])
    mm=next(r for r in measured if (r['source_id'],r['arm'])==k)
    ee=next(r for r in exports if (r['source_id'],r['arm'])==k)
    assert [r['start_seconds'] for r in rr]==[30*i for i in range(len(rr))]
    assert len(rr)==ss['windows']==mm['window_count'] and ee['frames']==mm['frames']
    assert abs(ee['sample_peak']-mm['source_peak'])<1e-7 and ee['out_of_range_fraction']==0
    duration=sum(r['valid_seconds'] for r in rr)
    assert abs(duration-ss['valid_seconds'])<1e-8 and abs(duration-mm['frames']/44100)<1e-8
    for metric,v in ss['scores'].items():assert abs(sum(r['scores'][metric]*r['valid_seconds'] for r in rr)/duration-v)<1e-10
result=dict(verified_utc=datetime.now(timezone.utc).isoformat(),status='complete',sources=12,streams=96,pcm_window_hashes_verified=816,coverage_verified=True,weighted_scores_verified=True,frozen_gain_lock_verified=True,headroom_capped=0,max_target_lufs_error=max(abs(r['target_error_lu']) for r in measured if r['target_error_lu'] is not None),listening='pending')
(A/'verification.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
