"""Matched-level codec round trips on six seconds of an archived mix."""
import argparse
from pathlib import Path
import numpy as np
import soundfile as sf
import torch
from diffusers import AutoencoderOobleck
from transformers import DacModel
from music2latent import EncoderDecoder

src = Path("outputs/audio_visual_review_10_20261110/audio")
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--clean", type=Path, default=src/"1283374_deg2_clean.wav")
parser.add_argument("--sonicmaster", type=Path, default=src/"1283374_deg2_sonicmaster.wav")
parser.add_argument("--out", type=Path, default=Path("outputs/codec_listen_1283374"))
parser.add_argument("--start", type=int, default=0)
args = parser.parse_args()
root = args.out
root.mkdir(exist_ok=True)
sr = 44100
torch.manual_seed(42)
torch.set_num_threads(4)

def read(branch):
    a,rate = sf.read(getattr(args,branch),start=args.start*sr,frames=7*sr,dtype="float32")
    assert rate==sr
    return torch.from_numpy(a.T.copy())

with torch.inference_mode():
    clean,sm = read("clean"),read("sonicmaster")
    sao = AutoencoderOobleck.from_pretrained("tmp/decoder_assets",local_files_only=True).eval()
    rt = sao.decode(sao.encode(clean[None]).latent_dist.mode()).sample[0]
    del sao
    dac = DacModel.from_pretrained("tmp/dac_44k",local_files_only=True).eval()
    def post(x):
        # DAC is mono: reconstruct each stereo channel separately through its codebooks.
        return torch.cat([dac(ch[None,None]).audio_values for ch in x],0)
    tracks = dict(clean=clean,sonicmaster=sm,sao=rt,dac_clean=post(clean),
                  dac_sm=post(sm),dac_sao=post(rt))
    del dac
    m = EncoderDecoder(device="cpu")
    m.gen.eval()
    tracks["m2l"] = torch.cat([m.decode(m.encode(ch[None])).reshape(1,-1) for ch in clean],0)

clips = {}
for key,value in tracks.items():
    a=value[:,:6*sr].T.cpu().numpy()
    assert a.shape==(6*sr,2) and np.isfinite(a).all()
    clips[key]=a*(.1/np.sqrt(np.mean(a*a)))
scale=min(1,.97/max(abs(a).max() for a in clips.values()))
for key,a in clips.items():
    sf.write(root/(key+".wav"),a*scale,sr,subtype="PCM_24")
for name,keys in dict(posthoc=["sonicmaster","dac_sm"],roundtrip=["clean","sao","dac_clean","m2l"],
                      sao_post=["sao","dac_sao"]).items():
    arrays=[]
    for k in keys:
        arrays.extend([np.zeros((sr//2,2)),clips[k]*scale])
    rendered=np.concatenate(arrays[1:])
    path=root/(name+".wav")
    sf.write(path,rendered,sr,subtype="PCM_24")
    decoded,rate=sf.read(path)
    assert rate==sr and np.max(abs(decoded-rendered))<2e-7
print("Verified",list(clips))
