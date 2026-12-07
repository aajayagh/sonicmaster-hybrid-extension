"""Static EQ transfer pilot. Run from the SonicMaster reproduction root."""
import csv
import json
import random
from pathlib import Path

import numpy as np
import scipy.signal as sig
from scipy.ndimage import gaussian_filter1d
import soundfile as sf
import torch
from torchaudio.functional import loudness

OUT = Path("outputs/eq_transfer_pilot")
BASE = Path("outputs/random_listening_190")
SR = 44100
N = 6 * SR
torch.set_num_threads(2)
rng = random.Random(391)
bands = dict(bright=(6000,22050), dark=(6000,22050), airy=(10000,22050),
             warm=(20,400), clarity=(4000,22050))
profile = [(20,60),(60,250),(250,500),(500,2000),(2000,4000),(4000,6000),
           (6000,10000),(10000,16000),(16000,20000)]


def read(path):
    y, sr = sf.read(path, dtype="float32", always_2d=True)
    assert sr == SR and y.shape[1] == 2 and np.isfinite(y).all()
    return y


def transfer(output, recon):
    def psd(y):
        f, p = sig.welch(y, SR, nperseg=8192, axis=0)
        return f, p.mean(axis=1)
    f, a = psd(output)
    _, b = psd(recon)
    floor = max(a.max(), b.max()) * 1e-9
    db = 10*np.log10((a+floor)/(b+floor))
    grid = np.linspace(np.log2(20), np.log2(SR/2), 1024)
    curve = gaussian_filter1d(np.interp(2**grid, f, db), (1/3)/(grid[1]-grid[0]))
    gains = np.interp(f, 2**grid, np.clip(curve,-20,20))
    return sig.firwin2(4097, f, 10**(gains/20), fs=SR)


def forward_sections(kind, params):
    if kind == "clarity":
        return sig.butter(params[0],4000,fs=SR,output="sos")
    if kind == "xband":
        freqs = np.geomspace(40,16000,params[0])
        q = freqs[-1]/(freqs[-1]-freqs[-2])/2
        rows = []
        for f, g in zip(freqs, params[1]):
            w = 2*np.pi*f/SR
            alpha = np.sin(w)/(2*q)
            a = 10**(g/20)  # dataset's db_to_gain
            rows.append([1+alpha*a,-2*np.cos(w),1-alpha*a,1+alpha/a,-2*np.cos(w),1-alpha/a])
    else:
        f = dict(bright=6000,dark=6000,airy=10000,warm=400)[kind]
        gain = params[0] if kind == "dark" else -params[0]
        a = 10**(gain/40)
        w = 2*np.pi*f/SR
        c, s = np.cos(w), np.sqrt(a)*np.sin(w)/0.707
        p, m = a+1, a-1
        if kind == "warm":
            rows = [[a*(p-m*c+s),2*a*(m-p*c),a*(p-m*c-s),p+m*c+s,-2*(m+p*c),p+m*c-s]]
        else:
            rows = [[a*(p+m*c+s),-2*a*(m+p*c),a*(p+m*c-s),p-m*c+s,2*(m-p*c),p-m*c-s]]
    rows = np.array(rows)
    return rows / rows[:,3,None]


def oracle(y, sections, kind):
    if kind == "clarity":
        f,h = sig.sosfreqz(sections,worN=np.linspace(0,SR/2,8193),fs=SR)
        fir = sig.firwin2(4097,f,np.minimum(10,1/np.maximum(abs(h),1e-12)),fs=SR)
        return sig.fftconvolve(y,fir[:,None],mode="same",axes=0)
    inv = sections[:,[3,4,5,0,1,2]].copy()
    return sig.sosfilt(inv/inv[:,3,None], y, axis=0)


def balance(y, kind):
    f,p = sig.welch(y.mean(axis=1),SR,nperseg=2048,noverlap=1536,detrend=False)
    def energy(b):
        return p[(f>=b[0]) & (f<b[1])].sum()
    if kind in bands:
        return np.array([energy(bands[kind])/p.sum()])
    v = np.array([energy(b) for b in profile])
    return v/np.linalg.norm(v)


def spectral_check(y, z, fir):
    f, h = sig.freqz(fir,worN=np.fft.rfftfreq(8192,1/SR),fs=SR)
    def mag(x):
        return abs(sig.stft(x.T,SR,nperseg=8192,noverlap=6144,boundary=None,padded=False)[2])
    a,b = mag(y),mag(z)
    keep = (a>a.max()*1e-3) & (f[None,:,None]>=40)
    delta = 20*np.log10(np.maximum(b,1e-12)/np.maximum(a,1e-12))
    residual = delta-20*np.log10(np.maximum(abs(h),1e-12))[None,:,None]
    return [float(np.sqrt(np.mean(v[keep]**2))) for v in (delta,residual)]


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf8"))


inv = {r["sample_id"]:r for r in load_json("artifacts/15_audio_triage_20261111/inventory.json")}
cards = {r["id"]:r for r in load_json(BASE/"review_data.json")["cards"]}
metadata = {}
with open("data/metadata/SonicMasterdataset.jsonl",encoding="utf8") as file:
    for line in file:
        rec = json.loads(line)
        if rec["id"] in cards:
            metadata[rec["id"]] = rec
with (BASE/"phieu_nghe_100_da_tong_hop.csv").open(encoding="utf-8-sig") as file:
    notes = list(csv.DictReader(file))
chosen = []
used = set()
for kind in ["bright","dark","airy","warm","xband","clarity","bright","warm","xband","clarity"]:
    for row in notes:
        sid = row["Mã mẫu"]
        c = cards[sid]
        vp = Path("tmp/rescore_failure_segments/vae")/(sid+"_vae.wav")
        if (c["source"] in used or c["metric"] != kind or c["vocal"]!="vocal" or
            "Robot / Auto-Tune" not in row["Nhóm lỗi Output"] or metadata[sid]["hidden_clipping"][0] or not vp.exists()):
            continue
        start = c["segments"][int(row["Đoạn"])-1]["start_frame"]
        chosen.append((sid,kind,start,vp))
        used.add(c["source"])
        break
assert len(chosen)==10, chosen
records = []
key = []
html = ['<!doctype html><html lang="vi"><meta charset="utf-8"><title>Nghe thử EQ</title><style>body{font:16px system-ui;max-width:920px;margin:2em auto;padding:0 1em}section{border-top:1px solid #bbb;padding:1em 0}label{display:inline-block;margin:.4em}audio{width:230px;vertical-align:middle}</style><h1>Nghe thử EQ trên giọng hát</h1><p>Nghe Clean và Input làm mốc. Với từng bản ẩn danh, chấm màu âm gần Clean đến đâu (1–5, 5 là gần nhất) và giọng có kim loại hơn Input không. Chấm độc lập rồi tải phiếu.</p>']
for idx,(sid,kind,start,vp) in enumerate(chosen,1):
    assets = inv[sid]["assets"]
    signals = {k:read(assets[k]["path"]) for k in ["clean","input","sonicmaster"]}
    signals["vae"] = read(vp)
    length = min(map(len,signals.values()))
    signals = {k:v[:length] for k,v in signals.items()}
    fir = transfer(signals["sonicmaster"],signals["vae"])
    y = signals["input"]
    params = cards[sid]["tracking"]["EQ"][1]
    sos = forward_sections(kind,params)
    forward = sig.sosfilt(sos,signals["clean"],axis=0)
    correlation = float(np.corrcoef(forward[SR:-SR:4].ravel(),y[SR:-SR:4].ravel())[0,1])
    signals["estimated"] = sig.fftconvolve(y,fir[:,None],mode="same",axes=0)
    signals["oracle"] = oracle(y,sos,kind)
    clips = {k:v[start:start+N] for k,v in signals.items()}
    assert all(v.shape==(N,2) and np.isfinite(v).all() for v in clips.values())
    raw,residual = spectral_check(clips["input"],clips["estimated"],fir)
    ref = balance(clips["clean"],kind)
    errors = {}
    levels = {}
    for k,v in clips.items():
        feat = balance(v,kind)
        errors[k] = float(abs(ref[0]-feat[0]) if kind in bands else max(0,1-np.dot(ref,feat)))
        levels[k] = float(loudness(torch.tensor(v.T.copy(),dtype=torch.float32),SR))
    target = min(-23,min(levels[k]+20*np.log10(.94/np.abs(v).max()) for k,v in clips.items()))
    order = list(clips)
    rng.shuffle(order)
    html.append(f'<section><h2>Đoạn {idx} · {kind}</h2>')
    mapping = {}
    for name,k in [(k,k) for k in ("clean","input")] + list(zip("ABCDEF",order)):
        fname = f'{idx:02}_{name}.wav'
        path = OUT/"audio"/fname
        sf.write(path,clips[k]*10**((target-levels[k])/20),SR,subtype="PCM_24")
        assert sf.info(path).frames==N
        html.append(f'<div>{name} <audio controls preload="none" src="audio/{fname}"></audio>')
        if name in list("ABCDEF"):
            mapping[name] = k
            for field,opts in [("EQ",["1","2","3","4","5"]),("Kim loại hơn",["Có","Không","Chưa rõ"])]:
                html.append(f'<label>{field} <select id="{idx}_{name}_{field}"><option></option>'+''.join(f'<option>{x}</option>' for x in opts)+'</select></label>')
        html.append('</div>')
    html.append('</section>')
    key.append(mapping)
    records.append(dict(id=sid,kind=kind,start_frame=start,params=params,forward_correlation=correlation,raw_log_change_db=raw,residual_db=residual,balance_error=errors,target_lufs=target,original_lufs=levels))
    print(idx,sid,kind,round(correlation,4),flush=True)
html.append("""<button id="save">Tải phiếu nghe JSON</button><script>
const fields=[...document.querySelectorAll('select')];
for(const s of fields){s.value=localStorage.getItem('eqpilot1'+s.id)||'';s.onchange=()=>localStorage.setItem('eqpilot1'+s.id,s.value)}
document.querySelector('#save').onclick=()=>{const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(Object.fromEntries(fields.map(s=>[s.id,s.value])),null,2)]));a.download='eq-ratings.json';a.click()};
for(const a of document.querySelectorAll('audio'))a.onplay=()=>document.querySelectorAll('audio').forEach(b=>{if(a!==b)b.pause()})
</script></html>""")
(OUT/"index.html").write_text(''.join(html),encoding="utf8")
for name,obj in [("results",records),("key",key)]:
    (OUT/(name+".json")).write_text(json.dumps(obj,indent=2),encoding="utf8")
