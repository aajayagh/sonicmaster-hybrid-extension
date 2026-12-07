"""Exercise identical real-audio crops through each untrained comparison arm."""
import json
import time

import soundfile as sf
import torch

from prepare import OUT, digest, write
from refiner import Refiner, RATE, loss

torch.set_num_threads(4)
rows = json.loads((OUT/"manifest.json").read_text())
cache = json.loads((OUT/"inference_timings.json").read_text())["samples"]
row = next(r for r in rows if r["id"] in cache)
sid = row["id"]
audio = []
for name, sha in [("x.flac",row["x_sha256"]),("s.wav",cache[sid]["sha256"]),("y.flac",row["y_sha256"])]:
    path = OUT/"pairs"/f"{sid}_{name}"
    assert digest(path.read_bytes()) == sha
    x,rate = sf.read(path,start=8*RATE,frames=4*RATE,dtype="float32",always_2d=True)
    assert rate == RATE and x.shape == (4*RATE,2)
    audio.append(torch.from_numpy(x.T.copy())[None])
x,s,y = audio
scores = {}
for arm in ["X","S","XS"]:
    torch.manual_seed(20261120)
    model=Refiner()
    start=time.perf_counter()
    out=model(x,s,arm)
    l=loss(y,out)
    l.backward()
    assert torch.isfinite(l) and all(torch.isfinite(p.grad).all() for p in model.parameters())
    scores[arm] = dict(status="pass",forward_backward_seconds=time.perf_counter()-start)
write("real_audio_smoke.json",dict(id=sid,arm_checks=scores,optimizer_updates=0))
print(scores)
