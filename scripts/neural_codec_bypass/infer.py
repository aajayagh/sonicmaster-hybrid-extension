"""Export a sealed checkpoint on manifest inputs, preserving raw sample scale."""
import argparse
import json
from pathlib import Path

import numpy as np
import soundfile as sf
import torch

from prepare import digest
from refiner import Refiner, RATE


@torch.inference_mode()
def export(checkpoint, manifest, dest, arm):
    torch.set_num_threads(4)
    model = Refiner().eval()
    model.load_state_dict(torch.load(checkpoint,map_location="cpu",weights_only=True))
    rows = json.loads(manifest.read_text(encoding="utf8"))
    dest.mkdir(parents=True,exist_ok=True)
    results = []
    for row in rows:
        def read(key):
            x,sr = sf.read(row[key],dtype="float32",always_2d=True)
            assert sr == RATE and x.shape[1] in (1,2) and np.isfinite(x).all()
            return torch.from_numpy(x.T.copy()).expand(2,-1)
        n = row["output_frames"]
        x = read("x")[...,:n] if arm != "S" else torch.zeros(2,n)
        s = read("s")[...,:n] if arm != "X" else torch.zeros(2,n)
        assert x.shape == s.shape == (2,n)
        # Four-second windows with half overlap and nonzero boundary support.
        width = RATE*4
        stride = width//2
        weight = torch.hann_window(width,periodic=False).clamp_min(1e-5)
        result = torch.zeros_like(x)
        total = torch.zeros(n)
        for start in range(0,n,stride):
            stop = min(start+width,n)
            a,b = x[:,start:stop],s[:,start:stop]
            if a.shape[-1] <= 1024:
                break  # This tail is already covered by the preceding window.
            window = weight[:stop-start]
            y = model(a[None],b[None],arm)[0]
            result[:,start:stop] += y*window
            total[start:stop] += window
        assert (total>0).all()
        y = (result/total).T.numpy()
        assert np.isfinite(y).all()
        path = dest/f"{row['id']}.wav"
        tmp = path.with_suffix(".part")
        sf.write(tmp,y,RATE,format="WAV",subtype="FLOAT")
        tmp.replace(path)
        results.append(dict(id=row["id"],sha256=digest(path.read_bytes()),frames=n,
                            peak=float(abs(y).max()),samples_outside_unit=int((abs(y)>1).sum())))
    (dest/"outputs_manifest.json").write_text(json.dumps(results,indent=2),encoding="utf8")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("arm",choices=("X","S","XS"))
    p.add_argument("checkpoint",type=Path)
    p.add_argument("manifest",type=Path)
    p.add_argument("output",type=Path)
    a=p.parse_args()
    export(a.checkpoint,a.manifest,a.output,a.arm)
