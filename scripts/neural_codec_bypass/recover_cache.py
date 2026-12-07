"""Recover original SonicMaster outputs from the prior verified flow latent cache."""
import hashlib
import json
import time
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
from diffusers import AutoencoderOobleck

from prepare import OUT, digest, write


@torch.inference_mode()
def main():
    torch.set_num_threads(4)
    rows = json.loads((OUT/"manifest.json").read_text(encoding="utf8"))
    timing = json.loads((OUT/"inference_timings.json").read_text())
    prior = json.loads(Path("outputs/decoder_mixed_latent_pilot/manifest.json").read_text(encoding="utf8"))
    recipes = {r["id"]:r for r in prior["sources"] if r["split"]=="train"}
    asset = Path("tmp/decoder_assets")
    prov = json.loads((asset/"provenance.json").read_text())
    lock = json.loads(Path("artifacts/14_run7000/reproduction_config_lock.json").read_text())["run_lock"]
    assert prior["flow_sha256"]==lock["weights_sha256"] and prior["vae_revision"]==prov["revision"]==lock["vae_revision"]
    for entry in prov["assets"]:
        with (asset/entry["file"]).open("rb") as f:
            import hashlib
            assert hashlib.file_digest(f,"sha256").hexdigest()==entry["sha256"]
    vae = AutoencoderOobleck.from_pretrained(asset,local_files_only=True).eval()
    for r in rows:
        sid = r["id"]
        if sid not in recipes or sid in timing["samples"]:
            continue
        assert recipes[sid]["prompt"] == r["prompt"]
        path = Path("tmp/decoder_mixed_latent_pilot")/f"train_{sid}.pt"
        x = OUT/"pairs"/f"{sid}_x.flac"
        y = OUT/"pairs"/f"{sid}_y.flac"
        assert digest(x.read_bytes())==r["x_sha256"] and digest(y.read_bytes())==r["y_sha256"]
        item = torch.load(path,weights_only=True,map_location="cpu")
        clean,sr = sf.read(y,dtype="float32",always_2d=True)
        assert sr==44100 and torch.equal(item["clean"],torch.from_numpy(clean.T.copy())[None])
        latent = item["z_flow"]
        assert latent.shape==(1,64,645) and torch.isfinite(latent).all()
        start = time.perf_counter()
        output = vae.decode(latent).sample[0].T.numpy()
        assert output.shape==(1320960,2) and np.isfinite(output).all()
        out = OUT/"pairs"/f"{sid}_s.wav"
        pending = out.with_suffix(".part")
        sf.write(pending,np.clip(output,-1,1),sr,format="WAV",subtype="PCM_16")
        pending.replace(out)
        timing["samples"][sid] = dict(seconds=time.perf_counter()-start,sha256=digest(out.read_bytes()),
            x_sha256=r["x_sha256"],prompt=r["prompt"],frames=len(output),origin="historical_flow_latent",
            latent_sha256=digest(path.read_bytes()), provenance="exact clean and prompt match against official row; original cache does not store input hash")
        write("inference_timings.json",timing)
        print(sid,timing["samples"][sid]["seconds"],flush=True)


if __name__=="__main__":
    main()
