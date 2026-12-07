"""Validate frozen smoke cache before any coefficient scoring."""
from pathlib import Path
import json,hashlib,io,csv
import numpy as np,soundfile as sf
from scipy.signal import correlate,correlation_lags
R=Path(r'D:\SonicMaster_Reproducing');O=R/'artifacts/10_vrg_pilot';D=O/'download_cache_smoke/vrg_cache_smoke';A=O/'smoke_analysis';A.mkdir(exist_ok=True)
assert (D.parent/'download_receipt.json').exists(),'Wait for full cache download'
status=json.loads((D/'status.json').read_text());assert status['status']=='complete' and status['samples']==28
records=json.loads((D/'manifest.json').read_text());receipts=json.loads((D/'receipts.json').read_text())
locked=[x for x in json.loads((O/'manifest.json').read_text(encoding='utf-8')) if x['smoke']]
assert {x['id'] for x in records}=={x['id'] for x in locked} and len(receipts)==28
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pcm(y):
    f=io.BytesIO();sf.write(f,y,44100,format='WAV',subtype='PCM_16');f.seek(0);return sf.read(f,always_2d=True)[0]
lags=[];samples=[]
for receipt in receipts:
    sid=receipt['sample_id'];p=D/'float_cache'/f'{sid}.npz';assert sha(p)==receipt['float_cache_sha256']
    for b,h in receipt['wav_hashes'].items():assert sha(D/'audio'/f'{sid}_{b}.wav')==h
    z=np.load(p);n=receipt['frames']['common'];assert n==min(receipt['frames'].values())
    for b in ['input','clean','vae','sonicmaster']:
        assert z[b].shape==(n,2) and z[b].dtype==np.float32 and np.isfinite(z[b]).all()
        y,sr=sf.read(D/'audio'/f'{sid}_{b}.wav',always_2d=True);assert sr==44100
        if b in ['input','clean']:assert np.array_equal(z[b],y[:n].astype('float32'))
        else:assert np.array_equal(pcm(np.clip(z[b],-1,1)),y[:n]),'Baseline export mismatch'
    # lambda/alpha zero must reproduce the baseline WAV exactly on the locked support.
    assert np.array_equal(pcm(np.clip(z['sonicmaster']+0*(z['input']-z['vae']),-1,1)),pcm(np.clip(z['sonicmaster'],-1,1)))
    for offset in [2,12,22]:
        sl=slice(offset*44100,(offset+3)*44100);x=z['input'][sl].mean(1).astype('float64');v=z['vae'][sl].mean(1).astype('float64')
        x-=x.mean();v-=v.mean();xc=correlate(v,x,method='fft');ls=correlation_lags(len(v),len(x));valid=np.flatnonzero(abs(ls)<=4410);j=valid[np.argmax(xc[valid])]
        lags.append(dict(sample_id=sid,offset_seconds=offset,lag_samples=int(ls[j]),correlation=float(xc[j]/(np.linalg.norm(x)*np.linalg.norm(v)+1e-20)),input_rms=float(np.sqrt(np.mean(x*x)))))
    samples.append(dict(sample_id=sid,common_frames=n,seconds=receipt['seconds'],input_frames=receipt['frames']['input'],vae_raw_peak=float(abs(z['vae']).max()),sonicmaster_raw_peak=float(abs(z['sonicmaster']).max())))
    print('VERIFIED',sid,flush=True)
reliable=[r for r in lags if r['correlation']>=.5 and r['input_rms']>1e-4]
covered={r['sample_id'] for r in reliable}
gate=len(covered)==28 and all(abs(r['lag_samples'])<=10 for r in reliable)
result=dict(status='complete',samples=28,source_count=4,wav_hashes_verified=112,float_hashes_verified=28,zero_coefficient_exact_pcm_identity=True,lag_rule='Before checking outputs: correlation>=0.5, RMS>1e-4, <=10 samples absolute lag for reliable windows, every sample covered. No fitted shifts.',reliable_lag_windows=len(reliable),total_lag_windows=len(lags),reliable_lag_range_samples=[min(r['lag_samples'] for r in reliable),max(r['lag_samples'] for r in reliable)] if reliable else None,timing_gate_passed=gate,total_inference_seconds=sum(x['seconds'] for x in samples),sample_receipts=samples,limitations='VAE timing gate is not a guarantee that residual contains useful detail; does not verify clean/SonicMaster phase alignment or quality.')
(A/'cache_audit.json').write_text(json.dumps(result,indent=2))
with (A/'vae_input_lag_windows.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(lags[0]));w.writeheader();w.writerows(lags)
print(json.dumps({k:v for k,v in result.items() if k!='sample_receipts'},indent=2))
