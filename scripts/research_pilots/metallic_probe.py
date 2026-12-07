"""SAO phase swaps and residual diagnostics on two archived stereo excerpts."""
import csv
import json
from pathlib import Path

import numpy as np
from scipy import signal
import soundfile as sf
import torch
from diffusers import AutoencoderOobleck

sr = 44100
root = Path("outputs/metallic_probe")
root.mkdir(exist_ok=True)
assets = Path("tmp/decoder_assets")
cfg = json.loads((assets/"config.json").read_text())
clock = sr / np.prod(cfg["downsampling_ratios"])
torch.set_num_threads(4)
vae = AutoencoderOobleck.from_pretrained(assets, local_files_only=True).eval()
sources = {
    "voice_piano": Path("outputs/audio_visual_review_10_20261110/audio/1283374_deg2_clean.wav"),
    "pain_vocal": Path("outputs/stem_bypass_339425/ref_stems/htdemucs_ft/339425_clean/vocals.wav"),
}
rows = []
report = {}
page = ['<meta charset="utf-8"><title>Âm sắc vocal</title><main style="max-width:52rem;margin:auto;font:17px system-ui"><h1>Đối chiếu biên độ và pha</h1>']

def envelope(a):
    bp = signal.sosfiltfilt(signal.butter(5,[1000,4000],fs=sr,btype="bandpass",output="sos"),a)
    e = abs(signal.hilbert(bp))
    return signal.resample_poly(e,1,49)[10:-10]

def spectrum(e):
    f,p = signal.welch(e,fs=sr/49,nperseg=1800,noverlap=900)
    return f,10*np.log10(p+1e-30)

def cep(a):
    _,_,z = signal.stft(a,fs=sr,nperseg=4096,noverlap=3072,boundary=None,padded=False)
    return np.fft.irfft(np.log(abs(z)+1e-8),axis=0).mean(axis=1)

for name,path in sources.items():
    wave,rate = sf.read(path,frames=8*sr,dtype="float32",always_2d=True)
    assert rate==sr and wave.shape==(8*sr,2)
    with torch.inference_mode():
        x=torch.from_numpy(wave.T.copy())[None]
        rec=vae.decode(vae.encode(x).latent_dist.mode()).sample[0].T.numpy()
    lag=[]
    for ch in range(2):
        a,b=wave[sr:4*sr,ch],rec[sr:4*sr,ch]
        c=signal.correlate(b-b.mean(),a-a.mean(),method="fft")
        lag.append(int(c[len(a)-1-2048:len(a)+2048].argmax()-2048))
    # Keep the same six seconds in both branches, leaving context at both ends.
    start=sr//2
    clean=wave[start:start+6*sr].T.astype("float64")
    recon=np.stack([rec[start+d:start+d+6*sr,i] for i,d in enumerate(lag)]).astype("float64")
    settings=dict(fs=sr,nperseg=2048,noverlap=1536,window="hann")
    C,R=[signal.stft(s,**settings)[2] for s in (clean,recon)]
    def inv(z):
        return signal.istft(z,**settings)[1][:,:clean.shape[1]]
    assert np.max(abs(inv(C)-clean))<1e-6
    clips=dict(clean=clean,recon=recon,a=inv(abs(R)*np.exp(1j*np.angle(C))),
               b=inv(abs(C)*np.exp(1j*np.angle(R))))
    folder=root/name
    folder.mkdir(exist_ok=True)
    for k,audio in clips.items():
        sf.write(folder/(k+"_raw.wav"),audio.T,sr,subtype="FLOAT")
    clips={k:a*(.10/np.sqrt(np.mean(a*a))) for k,a in clips.items()}
    scale=min(1,.97/max(abs(a).max() for a in clips.values()))
    page.append(f"<h2>{name}</h2>")
    seq=[]
    for k,title in zip(clips,["Clean","SAO","A · Biên độ SAO, pha clean","B · Biên độ clean, pha SAO"]):
        sf.write(folder/(k+".wav"),(clips[k]*scale).T,sr,subtype="PCM_24")
        page.append(f'<p>{title}<br><audio controls src="{name}/{k}.wav"></audio></p>')
        if k in ("a","b"):
            seq.extend([np.zeros((sr//2,2)),(clips[k]*scale).T])
    sf.write(folder/"A_B.wav",np.concatenate(seq[1:]),sr,subtype="PCM_24")
    channels=[]
    for i in range(2):
        stats={}
        for kind,a in (("clean",clean[i]),("recon",recon[i]),("residual",recon[i]-clean[i])):
            f,p=spectrum(envelope(a))
            prominence=[]
            for h in range(1,6):
                delta=abs(f-clock*h)
                prominence.append(round(float(np.max(p[delta<=.55])-np.median(p[(delta>=2)&(delta<=5)])),2))
            q=cep(a)
            idx=signal.find_peaks(q)[0]
            idx=idx[(idx>=int(.0005*sr))&(idx<=int(.020*sr))]
            top=idx[np.argsort(q[idx])[-3:][::-1]]
            stats[kind]=dict(clock_excess_db=prominence,cep_peaks_ms=(top*1000/sr).round(3).tolist())
            rows.extend((name,i,kind,"envelope_Hz_dB",float(t),float(v)) for t,v in zip(f,p) if t<=160)
            rows.extend((name,i,kind,"cepstrum_ms",j*1000/sr,float(q[j])) for j in range(22,883))
        channels.append(stats)
    report[name]=dict(lag_samples=lag,start_seconds=.5,duration_seconds=6,latent_hz=clock,channels=channels)
with (root/"spectra.csv").open("w",newline="") as file:
    writer=csv.writer(file);writer.writerow(["clip","channel","signal","spectrum","coordinate","value"]);writer.writerows(rows)
(root/"results.json").write_text(json.dumps(report,indent=2))
(root/"listen.html").write_text("\n".join(page)+"</main>",encoding="utf8")
print(json.dumps(report))
