"""Verify full-song PQ coverage and the exact PCM windows used on Kaggle."""
from pathlib import Path
from datetime import datetime, timezone
import json, hashlib, io
import numpy as np
import soundfile as sf

O = Path(r'D:\SonicMaster_Reproducing\artifacts\09_join_pilot')
D = O / 'combined12/join_smoke'
A = O / 'analysis_full12'
P = O / 'download_pq/join_full12_pq'
SR = 44100
records = json.loads((P/'window_scores.json').read_text())
songs = json.loads((P/'per_song.json').read_text())
exports = json.loads((P/'fullsong_export_diagnostics.json').read_text())
status = json.loads((P/'status.json').read_text())
protocol = json.loads((P/'protocol.json').read_text())
maps = json.loads((D/'chunk_map.json').read_text())
sids = sorted({m['source_id'] for m in maps})
assert status['status'] == 'complete' and len(records) == status['windows'] == 612
assert len(songs) == len(exports) == status['streams'] == 72
assert len(sids) == 12 and protocol['hashes_verified'] == 324
assert hashlib.sha256((P/'current_window.wav').read_bytes()).hexdigest() == records[-1]['pcm_window_sha256']
keys = [(r['source_id'],r['branch'],r['shift'],r['start_seconds']) for r in records]
assert len(set(keys)) == len(keys)
receipts = []
def verify(sid,branch,shift,y):
    rows = sorted([r for r in records if (r['source_id'],r['branch'],r['shift']) == (sid,branch,shift)],key=lambda r:r['start_seconds'])
    assert len(rows) == (len(y)+30*SR-1)//(30*SR)
    hashes = []
    for i,rec in enumerate(rows):
        st = i*30*SR
        raw = y[st:st+30*SR]
        assert rec['start_seconds'] == st/SR
        assert abs(rec['valid_seconds']-len(raw)/SR)<1e-9
        assert abs(rec['valid_seconds']+rec['padded_seconds']-30)<1e-9
        buf = io.BytesIO()
        sf.write(buf,np.clip(np.pad(raw,((0,30*SR-len(raw)),(0,0))),-1,1),SR,format='WAV',subtype='PCM_16')
        h = hashlib.sha256(buf.getvalue()).hexdigest()
        assert h == rec['pcm_window_sha256'], (sid,branch,shift,i,'PCM mismatch')
        assert all(np.isfinite(v) for v in rec['scores'].values())
        hashes.append(h)
    ss = [r for r in songs if (r['source_id'],r['branch'],r['shift']) == (sid,branch,shift)]
    ee = [r for r in exports if (r['source_id'],r['branch'],r['shift']) == (sid,branch,shift)]
    assert len(ss) == len(ee) == 1
    ss,ee=ss[0],ee[0]
    assert ss['windows'] == len(rows) and abs(ss['valid_seconds']-len(y)/SR)<1e-8
    assert ee['frames'] == len(y)
    assert abs(ee['raw_peak']-float(abs(y).max()))<1e-7
    assert abs(ee['raw_out_of_range_fraction']-float(np.mean(abs(y)>1)))<1e-8
    for metric,v in ss['scores'].items():
        mean = sum(r['valid_seconds']*r['scores'][metric] for r in rows)/sum(r['valid_seconds'] for r in rows)
        assert abs(mean-v)<1e-10
    if shift is not None:
        local,rate = sf.read(A/f'{sid}_shift{shift}_{branch}_anchored.wav',dtype='float32',always_2d=True)
        assert rate == SR and np.array_equal(local,y.astype('float32'))
    receipts.append(dict(source_id=sid,branch=branch,shift=shift,frames=len(y),windows=len(rows),all_pcm_hashes_match=True,coverage_complete=True))
    print('VERIFIED PQ',sid,branch,shift,len(rows),flush=True)

for sid in sids:
    c,sr=sf.read(D/'audio'/f'{sid}_clean.wav',always_2d=True)
    x,rate=sf.read(D/'audio'/f'{sid}_input.wav',always_2d=True)
    assert rate==sr==SR and x.shape==c.shape
    verify(sid,'clean',None,c)
    verify(sid,'input',None,x)
    for shift in [0,5]:
        ms=sorted([m for m in maps if m['source_id']==sid and m['shift']==shift],key=lambda m:m['index'])
        n=len(c)+shift*SR
        ys={b:np.zeros((n,2)) for b in ['vae','sonicmaster']}
        weight=np.zeros(n)
        for j,m in enumerate(ms):
            z=np.load(D/f'{sid}_shift{shift}_chunk{m["index"]}.npz')
            st=m['input_start'];ln=min(m['decoded_frames'],n-st);w=np.ones(ln)
            if j>0:w[:min(10*SR,ln)]=np.linspace(0,1,min(10*SR,ln))
            if j<len(ms)-1:w[-min(10*SR,ln):]*=np.linspace(1,0,min(10*SR,ln))
            for branch in ys:ys[branch][st:st+ln]+=z[branch][:ln]*w[:,None]
            weight[st:st+ln]+=w
        assert (weight[shift*SR:]>1e-8).all()
        for branch,y in ys.items():
            verify(sid,branch,shift,(y/np.maximum(weight[:,None],1e-8))[shift*SR:])
    (A/'pq_verification_progress.json').write_text(json.dumps(receipts,indent=2))
result=dict(verified_utc=datetime.now(timezone.utc).isoformat(),status='complete',sources=12,streams=72,windows=612,all_pcm_window_sha256_recomputed_and_matched=True,anchored_float32_audio_identical=True,weighted_scores_recomputed=True,whole_song_coverage=True,protocol='Extension: contiguous30s, zero-padded tail, valid-duration weighted per song; not direct paper full-song PQ')
(A/'pq_verification.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
