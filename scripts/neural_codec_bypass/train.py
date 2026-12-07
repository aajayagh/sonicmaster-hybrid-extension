"""Run matched training and validation on a verified real-output cache."""
import argparse
import json
import random
import time

import soundfile as sf
import torch

from prepare import OUT, digest, write
from refiner import Refiner, loss, RATE


def run(steps, accumulation):
    torch.set_num_threads(4)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    manifest_path = OUT/"manifest.json"
    rows = json.loads(manifest_path.read_text(encoding="utf8"))
    audit = json.loads((OUT/"split_audit.json").read_text(encoding="utf8"))
    cache = json.loads((OUT/"inference_timings.json").read_text(encoding="utf8"))["samples"]
    if audit["missing_test_hash_sources"]:
        raise SystemExit("Clean hash coverage incomplete. See split_audit.json.")
    if set(cache) != {r["id"] for r in rows}:
        raise SystemExit("Complete the frozen SonicMaster cache before matched training.")
    config = dict(steps=steps, accumulation=accumulation, seed=20261120, learning_rate=1e-4,
                  crop_seconds=4, manifest_sha256=digest(manifest_path.read_bytes()), device=device,
                  selection="lowest same-crop validation loss")
    conf_path = OUT/"train_config.json"
    if conf_path.exists():
        assert json.loads(conf_path.read_text()) == config
    write("train_config.json",config)

    def load(row):
        sid = row["id"]
        specs = [("x.flac",row["x_sha256"]),("s.wav",cache[sid]["sha256"]),("y.flac",row["y_sha256"])]
        wavs = []
        for name, sha in specs:
            path = OUT/"pairs"/f"{sid}_{name}"
            assert digest(path.read_bytes()) == sha
            y,sr = sf.read(path,dtype="float32",always_2d=True)
            assert sr == RATE
            t = torch.from_numpy(y.T.copy())
            wavs.append(t.expand(2,-1))
        return tuple(t[...,:1320960] for t in wavs)

    train = [load(r) for r in rows if r["split"]=="train"]
    val = [(r["id"],load(r)) for r in rows if r["split"]=="validation"]
    assert train and val
    length = 4*RATE
    interval = min(200, steps)
    for arm in ("X","S","XS"):
        torch.manual_seed(config["seed"])
        rng = random.Random(config["seed"])
        model = Refiner().to(device)
        opt = torch.optim.AdamW(model.parameters(),lr=config["learning_rate"])
        ckpt = OUT/f"{arm}_checkpoint.pt"
        scores = OUT/f"{arm}_scores.json"
        first = 0
        best = float("inf")
        if ckpt.exists():
            state = torch.load(ckpt,map_location=device,weights_only=False)
            assert state["config"] == config
            first,best = state["step"],state["best"]
            model.load_state_dict(state["model"])
            opt.load_state_dict(state["optimizer"])
            rng.setstate(state["rng"])
        start = time.perf_counter()
        for step in range(first+1,steps+1):
            opt.zero_grad(set_to_none=True)
            for _ in range(accumulation):
                a = rng.choice(train)
                offset = rng.randrange(0,1320960-length+1)
                x,s,y = [v[None,:,offset:offset+length].to(device) for v in a]
                l = loss(y,model(x,s,arm))
                assert l.isfinite()
                (l/accumulation).backward()
            opt.step()
            if step % interval and step != steps:
                continue
            values = {}
            with torch.inference_mode():
                for sid,a in val:
                    x,s,y = [v[None,:,8*RATE:8*RATE+length].to(device) for v in a]
                    values[sid] = float(loss(y,model(x,s,arm)))
            mean = sum(values.values())/len(values)
            if mean < best:
                best = mean
                write(scores.name,dict(step=step,validation_mean=mean,per_sample=values,
                                        status="mix_loss_only"))
                p = OUT/f"{arm}_best.pt"
                torch.save(model.state_dict(),p.with_suffix(".part"))
                p.with_suffix(".part").replace(p)
            torch.save(dict(config=config,step=step,best=best,model=model.state_dict(),
                            optimizer=opt.state_dict(),rng=rng.getstate()),ckpt.with_suffix(".part"))
            ckpt.with_suffix(".part").replace(ckpt)
            print(arm,step,mean,round(time.perf_counter()-start,1),flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--steps",type=int,default=2000)
    p.add_argument("--accumulation",type=int,default=8)
    a=p.parse_args()
    run(a.steps,a.accumulation)
