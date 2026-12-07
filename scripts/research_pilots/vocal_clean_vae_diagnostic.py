"""Build a matched listening set for the clean VAE round-trip diagnostic."""
import csv
import hashlib
import json
import math
from html import escape
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
from diffusers import AutoencoderOobleck

base = Path("outputs/random_listening_190")
out = Path("outputs/vocal_clean_vae_diagnostic")
assets = Path("tmp/decoder_assets")
rate, length = 44100, 264600
out.mkdir(exist_ok=True)
(out / "audio").mkdir(exist_ok=True)
torch.set_num_threads(4)
prov = json.loads((assets / "provenance.json").read_text())
for entry in prov["assets"]:
    with (assets / entry["file"]).open("rb") as f:
        assert hashlib.file_digest(f, "sha256").hexdigest() == entry["sha256"]
vae = AutoencoderOobleck.from_pretrained(assets, local_files_only=True).eval()
hop = math.prod(vae.config.downsampling_ratios)
assert hop == 2048 and vae.config.decoder_input_channels == 64
print("VAE ready", flush=True)

with (base / "phieu_nghe_100_da_tong_hop.csv").open(encoding="utf-8-sig", newline="") as f:
    notes = list(csv.DictReader(f))
inv = {r["sample_id"]: r for r in json.loads(Path("artifacts/15_audio_triage_20261111/inventory.json").read_text(encoding="utf8"))}
cards = {r["id"]: r for r in json.loads((base / "review_data.json").read_text(encoding="utf8"))["cards"]}
labels = {"clean":"Clean", "clean_vae":"Clean qua VAE", "input":"Input", "input_vae":"Input qua VAE", "output":"SonicMaster"}
seen = set()
records = []

def get_audio(path, start=0, frames=-1):
    data, sr = sf.read(path, start=start, frames=frames, dtype="float32", always_2d=True)
    assert sr == rate and data.shape[1] == 2 and np.isfinite(data).all()
    return data

def rms(y):
    return np.sqrt(np.mean(y.astype("float64") ** 2))

def publish():
    html = ['<!doctype html><html lang="vi"><meta charset="utf-8"><title>Vocal qua VAE</title>',
            '<style>body{font:16px system-ui;margin:2rem auto;padding:0 1rem;max-width:1050px;background:#eef3f6;color:#172b3e}section{background:white;margin:1rem 0;padding:1rem;border-radius:10px}.players{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:1rem}audio{display:block;width:100%}</style>',
            '<h1>Vocal qua VAE</h1><p>Nghe Clean và Clean qua VAE trước, sau đó so Input, Input qua VAE và SonicMaster. Các bản có cùng mốc 6 giây và được cân RMS để dễ nghe khác biệt về chất giọng.</p>']
    for rec in records:
        key = rec["key"]
        html.append(f'<section><h2>{escape(rec["id"])} · {rec["start_s"]:.3f}–{rec["start_s"]+6:.3f} s</h2><p>{escape(rec["degradation"])} · {escape(rec["note"])}</p><div class="players">')
        for branch, label in labels.items():
            html.append(f'<label>{label}<audio controls preload="none" src="audio/{key}_{branch}.wav"></audio></label>')
        html.append('</div></section>')
    html.append('<script>for(const a of document.querySelectorAll("audio"))a.addEventListener("play",()=>{for(const b of document.querySelectorAll("audio"))if(b!==a)b.pause()})</script></html>')
    (out/"index.html").write_text("".join(html), encoding="utf8")
    (out/"manifest.json").write_text(json.dumps({"revision":prov["revision"],"records":records},ensure_ascii=False,indent=2),encoding="utf8")

for r in notes:
    sid = r["Mã mẫu"]
    source = r["Bài nguồn"]
    if source in seen or r["Nhãn vocal nguồn"]!="vocal" or "Robot / Auto-Tune" not in r["Nhóm lỗi Output"]:
        continue
    seg = cards[sid]["segments"][int(r["Đoạn"])-1]
    key, start = seg["key"], seg["start_frame"]
    clean_info = inv[sid]["assets"]["clean"]
    with Path(clean_info["path"]).open("rb") as f:
        assert hashlib.file_digest(f,"sha256").hexdigest()==clean_info["sha256"]
    y = get_audio(clean_info["path"])
    # Keep the original latent clock and add context around the excerpt.
    left = max(0,(start//hop-32)*hop)
    right = min(len(y), (math.ceil((start+length)/hop)+32)*hop)
    with torch.inference_mode():
        latent = vae.encode(torch.from_numpy(y[left:right].T.copy())[None]).latent_dist.mode()
        decoded = vae.decode(latent).sample[0].T.numpy()
    clip = decoded[start-left:start-left+length]
    a = base/"audio"
    signals = {"clean":get_audio(a/f"{key}_clean_raw.wav"),"clean_vae":clip,
               "input":get_audio(a/f"{key}_input_raw.wav"),
               "input_vae":get_audio(Path("tmp/rescore_failure_segments/vae")/f"{sid}_vae.wav",start,length),
               "output":get_audio(a/f"{key}_sonicmaster_raw.wav")}
    assert np.array_equal(signals["clean"], y[start:start+length])
    assert all(z.shape==(length,2) and np.isfinite(z).all() and rms(z)>0 for z in signals.values())
    target = min(10**(-23/20), min(0.95*rms(z)/np.abs(z).max() for z in signals.values()))
    gains = {b:target/rms(z) for b,z in signals.items()}
    for b,z in signals.items():
        sf.write(out/"audio"/f"{key}_{b}.wav",z*gains[b],rate,subtype="FLOAT")
    records.append(dict(id=sid,key=key,start_s=start/rate,degradation=r["Suy hao Input theo metadata"],
                        note=r["Lỗi nghe Output"], clean_sha256=clean_info["sha256"],
                        gains_db={b:float(20*np.log10(g)) for b,g in gains.items()},
                        clean_vae_relative_rms_error=float(rms(clip-signals["clean"])/rms(signals["clean"]))))
    publish()
    seen.add(source)
    print(f"{len(records)}/10 {sid}",flush=True)
    if len(records)==10:
        break
assert len(records)==10
