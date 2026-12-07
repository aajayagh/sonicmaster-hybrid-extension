"""Create aligned mixes and listening controls for the Demucs bypass pilot."""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy import signal
import soundfile as sf

root = Path("outputs/stem_bypass_1283374")
sid = "1283374_deg2"
originals = Path("outputs/audio_visual_review_10_20261110/audio")
stems = root/"stems"/"htdemucs_ft"/(sid+"_input")
rate = 44100


def read(path):
    data, sr = sf.read(path, always_2d=True)
    assert sr == rate and data.shape[1] == 2 and np.isfinite(data).all()
    return data


def rms(x):
    return np.sqrt(np.mean(x*x))


def gentle_denoise(v):
    # Quietest half-second is only an estimated profile; keep the raw-vocal control.
    size = rate//2
    start = min(range(0,len(v)-size+1, size//2),key=lambda i:rms(v[i:i+size]))
    options = dict(fs=rate,nperseg=2048,noverlap=1536)
    _,_,profile = signal.stft(v[start:start+size].T,**options)
    floor = np.median(np.abs(profile[:,:,4:-4])**2,axis=(0,2))
    _,_,spectrum = signal.stft(v.T,**options)
    power = np.mean(abs(spectrum)**2,axis=0)
    mask = np.sqrt(np.clip(1-floor[:,None]/np.maximum(power,1e-30),10**(-3/10),1))
    _,wav = signal.istft(spectrum*mask,**options)
    return wav.T[:len(v)], start/rate


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sample",default="1283374_deg2")
    parser.add_argument("--clean",type=Path)
    parser.add_argument("--input",type=Path)
    parser.add_argument("--full",type=Path)
    parser.add_argument("--excerpt-seconds",type=int)
    args = parser.parse_args()
    sid = args.sample
    root = Path("outputs")/("stem_bypass_"+sid.split("_")[0])
    stems = root/"stems"/"htdemucs_ft"/(sid+"_input")
    clean, degraded, full = [read(path or originals/f"{sid}_{k}.wav") for path,k in
                             zip([args.clean,args.input,args.full],("clean","input","sonicmaster"))]
    v,b = [read(stems/f"{k}.wav") for k in ("vocals","no_vocals")]
    restored = read(root/"restored_backing.wav")
    filtered, profile_start = gentle_denoise(v)
    n = min(map(len,[clean,degraded,full,v,b,restored]))
    clean,degraded,full,v,b,filtered,restored = [a[:n] for a in (clean,degraded,full,v,b,filtered,restored)]
    gain = rms(restored)/rms(b)
    raw = restored+gain*v
    denoised = restored+gain*filtered
    tracks = {"ref":clean,"full":full,"bypass":raw,"split_sum":v+b,"denoise":denoised,
              "vocal":v,"vocal_filtered":filtered,"backing":restored}
    labels = {"ref":"Reference sạch","full":"A · SonicMaster trên cả mix",
              "split_sum":"B · Tách rồi ghép lại","bypass":"C · Nền qua SonicMaster + vocal gốc",
              "denoise":"D · Cùng nền + vocal giảm nhiễu tối đa 3 dB",
              "vocal":"Vocal tách riêng","vocal_filtered":"Vocal sau giảm nhiễu","backing":"Nền sau SonicMaster"}
    if args.excerpt_seconds:
        tracks = {k:a[:rate*args.excerpt_seconds] for k,a in tracks.items()}
    scales = {k:0.1/rms(a) for k,a in tracks.items()}
    # Identical listening gain for C and D so their accompaniment remains identical.
    scales["denoise"] = scales["bypass"]
    scales["vocal_filtered"] = scales["vocal"]
    headroom = min(1,0.98/max(scales[k]*np.max(abs(a)) for k,a in tracks.items()))
    html = [f'<!doctype html><html lang="vi"><meta charset="utf-8"><title>Vocal bypass · {sid}</title>',
            '<style>body{max-width:54rem;margin:2rem auto;font:17px system-ui;padding:0 1rem}audio{width:100%}h2{font-size:1rem}</style>',
            f'<h1>{sid} · So sánh giọng hát</h1><p>Nghe A rồi C ở cùng câu hát. So với reference nếu cần.</p>']
    if args.excerpt_seconds:
        a,c = (tracks[k]*scales[k]*headroom for k in ("full","bypass"))
        pause = np.zeros((rate//2,2))
        sf.write(root/"A_roi_C.wav",np.concatenate((a,pause,c)),rate,subtype="PCM_24")
        html.append('<h2>Nghe liền A rồi C</h2><audio controls src="A_roi_C.wav"></audio>')
    for k,a in tracks.items():
        filename = f"listen_{k}.wav"
        sf.write(root/filename,a*(scales[k]*headroom),rate,subtype="PCM_24")
        check = read(root/filename)
        assert check.shape == a.shape and np.max(abs(check)) < 1
        html.append(f'<h2>{labels[k]}</h2><audio controls preload="metadata" src="{filename}"></audio>')
    html.append("""<script>let active;for(const p of document.querySelectorAll('audio'))p.onplay=()=>{
    if(active && active!==p && !active.paused){p.currentTime=active.currentTime;active.pause()}active=p}</script></html>""")
    (root/"listen.html").write_text("\n".join(html),encoding="utf-8")
    reference_scale = np.sum(clean*degraded)/np.sum(degraded*degraded)
    with Path("data/metadata/SonicMasterdataset.jsonl").open(encoding="utf8") as stream:
        prompt = next(r["prompt"] for r in map(json.loads,stream) if r["id"] == sid)
    report = dict(clip=sid, prompt=prompt,sr=rate,frames=n, listening_frames=len(tracks["ref"]),
        separator="htdemucs_ft",vocal_mix_gain_db=20*np.log10(gain),profile_start_seconds=profile_start,
        profile_type="quietest 0.5 s, noise-only status unverified",max_attenuation_db=3,
        split_sum_relative_error=rms(v+b-degraded)/rms(degraded),
        vocal_removed_relative_rms=rms(v-filtered)/rms(v),
        input_vs_clean_correlation=np.corrcoef(clean.ravel(),degraded.ravel())[0,1],
        matched_input_residual_relative_rms=rms(clean-reference_scale*degraded)/rms(clean))
    (root/"results.json").write_text(json.dumps(report,indent=2))
    print(report)


if __name__ == "__main__":
    main()
