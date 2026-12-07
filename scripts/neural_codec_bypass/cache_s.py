"""Create a reproducible s_real cache and benchmark actual SonicMaster cost."""
import argparse
import json
import sys
import time
from pathlib import Path

from prepare import OUT, digest, write

sys.path.insert(0,str(Path("scripts/research_pilots").resolve()))
from decoder_mixed_latent_pilot import load_flow, torch
from diffusers import AutoencoderOobleck
import numpy as np
import soundfile as sf


@torch.inference_mode()
def cache(limit):
    rows = json.loads((OUT/"manifest.json").read_text(encoding="utf8"))
    torch.set_num_threads(4)
    times_path = OUT/"inference_timings.json"
    records = json.loads(times_path.read_text())["samples"] if times_path.exists() else {}
    todo = [r for r in rows if r["id"] not in records]
    if not todo:
        return
    start = time.perf_counter()
    flow = load_flow()
    vae = AutoencoderOobleck.from_pretrained("tmp/decoder_assets",local_files_only=True).eval()
    setup = time.perf_counter()-start
    for row in todo[:limit]:
        sid = row["id"]
        x_path = OUT/"pairs"/f"{sid}_x.flac"
        assert digest(x_path.read_bytes()) == row["x_sha256"]
        x,sr = sf.read(x_path,dtype="float32",always_2d=True)
        if x.shape == (1323000,1):
            x = np.repeat(x,2,axis=1)
        assert sr == 44100 and x.shape == (1323000,2)
        start = time.perf_counter()
        z = vae.encode(torch.from_numpy(x.T.copy())[None]).latent_dist.mode()
        restored = flow.inference_flow(z.transpose(1,2), row["prompt"],num_inference_steps=10,
                                        guidance_scale=1.,duration=30,seed=0,solver="Euler",
                                        disable_progress=True)
        s = vae.decode(restored.transpose(1,2)).sample[0].T.numpy()
        assert np.isfinite(s).all() and s.shape == (1320960,2)
        path = OUT/"pairs"/f"{sid}_s.wav"
        pending = path.with_suffix(".part")
        sf.write(pending,np.clip(s,-1,1),sr,format="WAV",subtype="PCM_16")
        pending.replace(path)
        records[sid] = dict(seconds=time.perf_counter()-start,sha256=digest(path.read_bytes()),
                            x_sha256=row["x_sha256"],prompt=row["prompt"],frames=len(s))
        write("inference_timings.json",dict(device="CPU",setup_seconds_this_run=setup,samples=records))
        print(sid,records[sid]["seconds"],flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--limit",type=int)
    cache(p.parse_args().limit)
