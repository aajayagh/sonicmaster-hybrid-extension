"""Measure complementary restoration and vocal detail on previously labeled robot clips."""
import csv
import sys
from pathlib import Path

sys.path.append(str(Path("tmp/rescore_failure_segments/scoring-env/Lib/site-packages").resolve()))
import librosa
import numpy as np
from scipy import signal
import soundfile as sf
import torch
from demucs.apply import apply_model
from demucs.pretrained import get_model

from prepare import OUT, write




RATE = 44100
REVIEW = Path("outputs/random_listening_190")


def read(path, start=0, frames=-1):
    audio, rate = sf.read(path,start=start,frames=frames,dtype="float32",always_2d=True)
    assert rate==RATE and audio.shape[1]==2 and np.isfinite(audio).all(), path
    return audio


def selected_segments():
    with (REVIEW/"metrics_6s/chi_tiet_6s.csv").open(encoding="utf-8-sig") as f:
        rows = [r for r in csv.DictReader(f) if "Robot / Auto-Tune" in r["groups"]]
    return sorted(rows,key=lambda r:(r["sample_id"],float(r["start_s"])))


def mix_and_paths(row, outputs):
    sid = row["sample_id"]
    key = f"{sid}_{int(row['segment']):02d}"
    mixes = {k:read(REVIEW/"audio"/f"{key}_{k}_raw.wav") for k in ("clean","input","sonicmaster")}
    length = len(mixes["clean"])
    mixes["pa1"] = read(outputs[sid],round(float(row["start_s"])*RATE),length)
    assert all(a.shape==(6*RATE,2) for a in mixes.values()), (key,[a.shape for a in mixes.values()])
    return mixes


def compute_kl(output, clean):
    p = output.mean(axis=1)
    q = clean.mean(axis=1)
    p = p / (p.sum() + 1e-10)
    q = q / (q.sum() + 1e-10)
    return (p * np.log((p + 1e-10) / (q + 1e-10))).sum()


def kl_for_mixes(mixes):
    mel = {k:librosa.power_to_db(librosa.feature.melspectrogram(y=a.astype(np.float64).mean(axis=1),sr=RATE, n_fft=2048, hop_length=512, n_mels=128),
                                 ref=np.max) for k,a in mixes.items()}
    return {k:float(1000*compute_kl(a,mel["clean"])) for k,a in mel.items() if k!="clean"}


def spectrum(a):
    return abs(signal.stft(a.T,fs=RATE,nperseg=4096,noverlap=3072,boundary=None,padded=False)[2])


@torch.inference_mode()
def vocal_proxy(model, mixes):
    clean = torch.from_numpy(mixes["clean"].T.copy())
    mono = clean.mean(dim=0)
    mean,std = mono.mean(),mono.std().clamp_min(1e-6)
    stems = apply_model(model,((clean-mean)/std)[None],shifts=0,device="cpu")[0]*std
    index = model.sources.index("vocals")
    voice = spectrum(stems[index].T.numpy())
    acc = spectrum((stems.sum(0)-stems[index]).T.numpy())
    f = np.fft.rfftfreq(4096,1/RATE)
    dominant = (voice>acc) & (voice>voice.max()*0.01) & ((f>=350)&(f<=8000))[None,:,None]
    if dominant.sum()<100:
        return None
    fine = {}
    for key,wave in mixes.items():
        power = spectrum(wave)
        log = 20*np.log10(np.maximum(power,1e-6))
        cep = np.fft.irfft(log,axis=1)
        cep[:,:60,:] = 0
        cep[:,-59:,:] = 0
        fine[key] = np.fft.rfft(cep,axis=1).real
    return {key:float(np.abs(value-fine["clean"])[dominant].mean())
            for key,value in fine.items() if key!="clean"}


def run():
    torch.set_num_threads(4)
    outputs = {p.stem:p for p in Path("artifacts/10_extension").glob("*/hybrid_v2/out_wav/*.wav")}
    rows = selected_segments()
    results = []
    for row in rows:
        mix = mix_and_paths(row,outputs)
        kl = kl_for_mixes(mix)
        record = dict(id=row["sample_id"],segment=int(row["segment"]),start_s=float(row["start_s"]),
                      degradation=row["input_degradation"], pa1_equals_sonicmaster=bool(
                          np.array_equal(mix["pa1"],mix["sonicmaster"])),
                      kl=kl, previous_input_kl=float(row["input_KL_x1000"]),
                      previous_sonicmaster_kl=float(row["sonicmaster_KL_x1000"]))
        results.append(record)
    assert max(abs(r["kl"][k]-r[f"previous_{k}_kl"]) for r in results for k in ("input","sonicmaster")) < 1e-6
    write("robot_pa1_mix.json",results)
    print("Mix",len(results),sum(r["pa1_equals_sonicmaster"] for r in results),flush=True)
    model = get_model("04573f0d",repo=Path("tmp/separator_models")).eval()
    seen = set()
    for row,record in zip(rows,results):
        source = record["id"].split("_")[0]
        if source in seen:
            continue
        seen.add(source)
        record["fine_vocal_mae_db"] = vocal_proxy(model,mix_and_paths(row,outputs))
        write("robot_pa1_vocal.json",[r for r in results if "fine_vocal_mae_db" in r])
        print(source,record["fine_vocal_mae_db"],flush=True)


if __name__=="__main__":
    run()
