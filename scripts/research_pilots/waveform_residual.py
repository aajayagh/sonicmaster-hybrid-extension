"""Evaluate x + (SonicMaster - VAE) on two archived, synchronous predictions."""
import json
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import correlate

root = Path("outputs/waveform_residual")
source = Path("outputs/audio_visual_review_10_20261110/audio")
job = Path("artifacts/14_run7000/autopilot/jobs/s12")
files = {
    "1283374_deg2": [source/f"1283374_deg2_{k}.wav" for k in ("input","vae","sonicmaster","clean")],
    "339425_deg3": [job/"stage/audio/339425_deg3_input.wav",
                    Path("tmp/rescore_failure_segments/vae/339425_deg3_vae.wav"),
                    job/"sonicmaster_wav/339425_deg3.wav",job/"stage/audio/339425_clean.wav"],
}
def rms(a):
    return np.sqrt(np.mean(a*a))

def lag(x, y):
    # Positive means y lags x. Use stereo cross-correlation near the known file origin.
    limit = 2048
    w = slice(44100, 4*44100)
    c = sum(correlate(y[w,i], x[w,i], method="fft") for i in range(2))
    centre = len(x[w])-1
    return int(np.argmax(c[centre-limit:centre+limit+1])-limit)

for sid, paths in files.items():
    audio = []
    for p in paths:
        data, rate = sf.read(p, always_2d=True)
        assert rate == 44100 and data.shape[1] == 2
        audio.append(data)
    n = min(map(len,audio))
    x,v,s,ref = [a[:n] for a in audio]
    delay = lag(x,v)
    lo,hi = max(0,-delay), min(n,n-delay)
    flow_lag = lag(x,s)
    x,ref = x[lo:hi],ref[lo:hi]
    v,s = v[lo+delay:hi+delay],s[lo+delay:hi+delay]
    residual = x+(s-v)
    out = root/sid
    out.mkdir(parents=True,exist_ok=True)
    sf.write(out/"residual.wav",residual,rate,subtype="FLOAT")
    tracks = {"reference":ref,"sonicmaster":s,"residual":residual}
    if sid.startswith("128"):
        tracks["gain_only"] = x/0.003
    clips = {k:a[:6*rate] for k,a in tracks.items()}
    clips = {k:a*(0.10/rms(a)) for k,a in clips.items()}
    gain = min(1,0.97/max(np.max(np.abs(c)) for c in clips.values()))
    gap = np.zeros((rate//2,2))
    sequence=[]
    for k,c in clips.items():
        sequence.extend([gap,c*gain])
        sf.write(out/(k+"_6s.wav"),c*gain,rate,subtype="PCM_24")
    pair=np.concatenate([clips["sonicmaster"]*gain,gap,clips["residual"]*gain])
    for name,wave in [("compare",np.concatenate(sequence[1:])),("A_C",pair)]:
        sf.write(out/(name+".wav"),wave,rate,subtype="PCM_24")
        check,sr=sf.read(out/(name+".wav"))
        assert sr==rate and check.shape==wave.shape and np.max(abs(check-wave))<2e-7
    result=dict(vae_lag=delay,flow_lag=flow_lag,
                update_vs_sonicmaster_db=20*np.log10(rms(residual-s)/rms(s)),
                rms_matched_error={k:rms(a/rms(a)-ref/rms(ref)) for k,a in tracks.items()})
    (out/"results.json").write_text(json.dumps(result,indent=2))
    print(sid,result)
