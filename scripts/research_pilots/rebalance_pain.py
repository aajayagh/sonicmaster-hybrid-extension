"""Reference-assisted listening ablation on the first six seconds of Pain."""
import json
from pathlib import Path

import numpy as np
from scipy import ndimage, signal
import soundfile as sf

from listen_vocal_bypass import read, rms, rate

root = Path("outputs/stem_bypass_339425")
out = root / "balance"
out.mkdir(exist_ok=True)
frames = 6*rate
def excerpt(path):
    return read(path)[:frames]

def db(x):
    return 20*np.log10(np.maximum(x,1e-12))

def levels(x):
    return np.sqrt(np.mean(x.reshape(24,-1,2)**2,axis=(1,2)))

vdir = root/"stems/htdemucs_ft/339425_deg3_input"
rdir = root/"ref_stems/htdemucs_ft/339425_clean"
v,b = [excerpt(vdir/name) for name in ("vocals.wav","no_vocals.wav")]
rv,rb = [excerpt(rdir/name) for name in ("vocals.wav","no_vocals.wav")]
music = excerpt(root/"restored_backing.wav")
ref = excerpt(Path("artifacts/14_run7000/autopilot/jobs/s12/stage/audio/339425_clean.wav"))
old_gain = 10**(json.loads((root/"results.json").read_text())["vocal_mix_gain_db"]/20)
target_ratio = rms(rv)/rms(rb)
estimated_gain = target_ratio*rms(music)/rms(v)
# Audition a fixed +3 dB against C, since the listener hears the voice as recessed.
gain = old_gain*10**(3/20)

# Try attenuating bins shared with the accompaniment. Use one smooth mask for stereo.
stft = dict(fs=rate,nperseg=2048,noverlap=1536)
_,_,V = signal.stft(v.T,**stft)
_,_,B = signal.stft(b.T,**stft)
pv,pb = (np.mean(abs(a)**2,axis=0) for a in (V,B))
smooth = lambda a: ndimage.gaussian_filter(a,(1.5,3))
cross = np.mean(V*B.conj(),axis=0)
coherence = abs(smooth(cross.real)+1j*smooth(cross.imag))**2/(smooth(pv)*smooth(pb)+1e-30)
mask = 1-(1-10**(-6/20))*np.clip(coherence,0,1)*smooth(pb)/(smooth(pb)+smooth(pv)+1e-30)
_,filtered = signal.istft(V*mask,**stft)
filtered = filtered.T[:frames]
# Restore the dry vocal's local envelope after filtering, with bounded smooth gain.
centres = (np.arange(24)+0.5)*rate/4
correction = np.clip(db(levels(v)/levels(filtered)),-3,3)
filtered *= 10**(np.interp(np.arange(frames),centres,correction)[:,None]/20)
filtered *= rms(v)/rms(filtered)
old = music+old_gain*v
new = music+gain*v
trial = music+gain*filtered
reference_gain = rms(music)/rms(rb)
tracks = dict(ref=ref*reference_gain,old=old,new=new,trial=trial,
              ref_voice=rv*reference_gain,dry=gain*v,filtered=gain*filtered)
scale = min(0.1/rms(tracks["ref"]),0.97/max(np.abs(a).max() for a in tracks.values()))
labels = dict(ref="Reference",old="C cũ",new="C cân lại vocal",trial="C cân lại + thử giảm nhạc lọt",
              ref_voice="Vocal ước lượng từ reference",dry="Vocal đã cân",filtered="Vocal thử giảm nhạc lọt")
html = ['<!doctype html><meta charset="utf-8"><title>Pain · Cân lại vocal</title><main style="max-width:48rem;margin:auto;font:17px system-ui"><h1>Pain · Cân lại vocal</h1>']
for key,data in tracks.items():
    sf.write(out/(key+".wav"),data*scale,rate,subtype="PCM_24")
    check = read(out/(key+".wav"))
    assert check.shape==(frames,2) and np.max(abs(check-scale*data))<2e-7
    html.append(f'<p>{labels[key]}<br><audio controls src="{key}.wav"></audio></p>')
joined=np.concatenate((tracks["ref"],np.zeros((rate//2,2)),new,np.zeros((rate//2,2)),trial))
sf.write(out/"compare.wav",joined*scale,rate,subtype="PCM_24")
assert len(read(out/"compare.wav"))==3*frames+rate
(out/"listen.html").write_text("\n".join(html)+"</main>",encoding="utf8")
report=dict(sample="339425_deg3",range_seconds=[0,6],source="Demucs estimates on clean reference",
            original_gain_db=db(old_gain),updated_gain_db=db(gain),reference_estimated_gain_db=db(estimated_gain),
            reference_vocal_to_band_db=db(target_ratio),old_vocal_to_band_db=db(rms(old_gain*v)/rms(music)),
            filter_residual_vs_vocal_rms_db=db(rms(v-filtered)/rms(v)),
            filter_vs_dry_max_quarter_second_level_difference_db=np.max(abs(db(levels(filtered)/levels(v)))),
            listener_feedback="A còn tiếng kim loại. C giống ref hơn, vocal nhỏ. Stem vocal còn nhạc; sau khử nhiễu âm lượng không đều và nhỏ so với ref.")
(out/"results.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
print({k:v for k,v in report.items() if k!="listener_feedback"})
