"""Freeze per-song gains and exact input identity before new PQ scoring."""
from pathlib import Path
from datetime import datetime,timezone
import json,hashlib,io
import numpy as np,soundfile as sf,pyloudnorm as pyln
R=Path(r'D:\SonicMaster_Reproducing')
J=R/'artifacts/09_join_pilot';A=J/'analysis_full12';D=J/'combined12/join_smoke'
O=R/'artifacts/11_level_export_controls';O.mkdir(exist_ok=True)
assert (O/'PROTOCOL.md').exists()
assert json.loads((A/'pq_verification.json').read_text())['all_pcm_window_sha256_recomputed_and_matched']
records=json.loads((J/'manifest.json').read_text())
meter=pyln.Meter(44100);rows=[];gains={}
for rec in sorted(records,key=lambda x:x['source_id']):
    sid=rec['source_id'];gains[sid]={}
    for branch in ['clean','input','vae','sonicmaster']:
        path=D/'audio'/f'{sid}_{branch}.wav' if branch in ['clean','input'] else A/f'{sid}_shift0_{branch}_anchored.wav'
        y,sr=sf.read(path,always_2d=True);assert sr==44100 and y.shape[1]==2
        peak=float(abs(y).max());level=float(meter.integrated_loudness(y))
        assert np.isfinite(level) and peak>0 and .25*peak<=.98
        requested=10**((-18-level)/20);gain=min(requested,.98/peak)
        gains[sid][branch]=gain
        row=dict(source_id=sid,branch=branch,source_path=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),frames=len(y),source_lufs=level,source_peak=peak,target_lufs=-18,requested_gain=requested,applied_gain=gain,headroom_capped=bool(gain<requested-1e-12),predicted_target_lufs=level+20*np.log10(gain),common_gain=.25)
        rows.append(row)
    print('LOCKED',sid,flush=True)
lock=dict(created_utc=datetime.now(timezone.utc).isoformat(),protocol_sha256=hashlib.sha256((O/'PROTOCOL.md').read_bytes()).hexdigest(),sample_rate=44100,sources=12,streams=96,expected_windows=816,common_gain=.25,target_lufs=-18,gains=gains,source_receipts=rows)
(O/'gain_lock.json').write_text(json.dumps(lock,indent=2))
(O/'status.json').write_text(json.dumps(dict(status='prepared',PQ='not_submitted',sources=12,source_files_verified=48,headroom_capped=sum(r['headroom_capped'] for r in rows)),indent=2))
print('PREPARED',len(rows),'source files; capped',sum(r['headroom_capped'] for r in rows))
