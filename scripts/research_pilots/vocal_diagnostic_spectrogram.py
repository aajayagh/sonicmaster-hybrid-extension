"""Draw matched spectrograms from separated vocals in the diagnostic set."""
import json
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
from demucs.apply import apply_model
from demucs.pretrained import get_model
from PIL import Image, ImageDraw
from scipy.signal import stft

root = Path("outputs/vocal_clean_vae_diagnostic")
torch.set_num_threads(3)
model = get_model("htdemucs_ft").eval()
index = model.sources.index("vocals")
branches = {"clean":"Clean", "clean_vae":"Clean after VAE", "output":"SonicMaster"}
for rec in json.loads((root/"manifest.json").read_text(encoding="utf8"))["records"][:2]:
    key = rec["key"]
    spectrograms = []
    for branch in branches:
        x, sr = sf.read(root/"audio"/f"{key}_{branch}.wav",dtype="float32",always_2d=True)
        assert sr == model.samplerate
        wave = torch.from_numpy(x.T.copy())
        ref = wave.mean(0)
        mean, std = ref.mean(), ref.std()
        with torch.inference_mode():
            voc = apply_model(model, ((wave-mean)/std)[None], shifts=0)[0,index]*std+mean
        f, t, z = stft(voc.numpy(), fs=sr, nperseg=2048,noverlap=1792)
        power = np.mean(abs(z)**2,axis=0)
        spectrograms.append(10*np.log10(np.maximum(power,1e-12)))
        print(key, branch,flush=True)
    top=max(s.max() for s in spectrograms)
    out=Image.new("RGB",(930,770),"white")
    d=ImageDraw.Draw(out)
    d.text((20,10),f"{key} | Demucs vocal estimate | Shared scale {top-65:.0f} to {top:.0f} dB",fill="black")
    for i,(label,s) in enumerate(zip(branches.values(),spectrograms)):
        offset=35+i*241
        d.text((62,offset),label,fill="black")
        v=np.clip((s[f<=16000]-top+65)/65,0,1)
        img=Image.fromarray(np.uint8(v[::-1]*255)).resize((840,185),Image.Resampling.BILINEAR)
        out.paste(img,(62,offset+18))
        for hz in (0,4000,8000,12000,16000):
            y=offset+18+int(184*(1-hz/16000))
            d.text((14,y-5),f"{hz//1000} kHz",fill="black")
        for sec in range(7):
            d.text((62+int(833*sec/6),offset+207),f"{sec}s",fill="black")
    out.save(root/f"{key}_vocal_spectrogram.png")
