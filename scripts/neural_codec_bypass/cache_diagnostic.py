"""Matched diagnostic on verified local pairs. Never selects a formal candidate."""
import json
import random
import time

import soundfile as sf
import torch

from prepare import OUT, digest, write
from refiner import Refiner, RATE, loss


def load_fold(held_index):
    torch.set_num_threads(4)
    seed, steps, length = 20261120, 64, 2*RATE
    manifest = json.loads((OUT/"manifest.json").read_text())
    cache = json.loads((OUT/"inference_timings.json").read_text())["samples"]
    diagnostic_ids = {"1075560_deg7", "1419340_deg1", "1419403_deg1"}
    assert diagnostic_ids <= cache.keys()
    roster = [r for r in manifest if r["id"] in diagnostic_ids]
    assert len(roster)==3 and len({r["source_id"] for r in roster})==3
    random.Random(seed).shuffle(roster)
    held = roster.pop(held_index)
    earlier = roster
    def audio(r):
        sid = r["id"]
        sample = cache[sid]
        assert sample["x_sha256"]==r["x_sha256"] and sample["prompt"]==r["prompt"]
        waves = []
        for suffix, sha in [("x.flac",r["x_sha256"]),("s.wav",sample["sha256"]),("y.flac",r["y_sha256"])]:
            p = OUT/"pairs"/f"{sid}_{suffix}"
            assert digest(p.read_bytes())==sha
            y,sr = sf.read(p,dtype="float32",always_2d=True)
            assert sr==RATE and len(y)>=1320960
            waves.append(torch.from_numpy(y.T.copy())[None].expand(1,2,-1)[...,:1320960])
        return waves

    fit, held_audio = [audio(r) for r in earlier], audio(held)
    validation = [[z[..., t*RATE:t*RATE+length] for z in held_audio] for t in (3,9,15,21)]
    rng = random.Random(seed)
    crops = [(rng.randrange(len(fit)),rng.randrange(1320960-length+1)) for _ in range(steps)]
    return seed, steps, length, earlier, held, fit, validation, crops


def run(held_index=2, xs_anchor="input"):
    seed, steps, length, earlier, held, fit, validation, crops = load_fold(held_index)
    config = dict(seed=seed,steps=steps,crop_frames=length,
                  fit=[r["id"] for r in earlier],diagnostic_only=[held["id"]],
                  provenance="availability subset; not the locked pilot or a holdout estimate")
    prefix = "cache_diagnostic" if held_index==2 else f"cache_diagnostic_fold_{held_index}"
    if xs_anchor == "sonicmaster":
        prefix += "_s_anchor"
    config["xs_anchor"] = xs_anchor
    write(f"{prefix}_config.json",config)

    results = {}
    with torch.no_grad():
        results["identity"] = dict(x=sum(float(loss(y,x)) for x,s,y in validation)/len(validation),
                                   s=sum(float(loss(y,s)) for x,s,y in validation)/len(validation))
    for arm in (("XS",) if xs_anchor=="sonicmaster" else ("X","S","XS")):
        torch.manual_seed(seed)
        model = Refiner()
        opt = torch.optim.AdamW(model.parameters(),lr=1e-4)
        start = time.perf_counter()
        opt_steps = []
        for idx,offset in crops:
            x,s,y = [z[...,offset:offset+length] for z in fit[idx]]
            opt.zero_grad(set_to_none=True)
            value = loss(y,model(x,s,arm,xs_anchor=xs_anchor))
            assert torch.isfinite(value)
            value.backward()
            opt.step()
            opt_steps.append(float(value.detach()))
        with torch.no_grad():
            scores = [float(loss(y,model(x,s,arm,xs_anchor=xs_anchor))) for x,s,y in validation]
        results[arm] = dict(held_source_mean=sum(scores)/len(scores),held_crop_losses=scores,
                            fit_last_8_mean=sum(opt_steps[-8:])/8,seconds=time.perf_counter()-start)
        write(f"{prefix}_results.json",results)
        print(arm,results[arm]["held_source_mean"],flush=True)


if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--held-index",type=int,choices=(0,1,2),default=2)
    parser.add_argument("--xs-anchor",choices=("input","sonicmaster"),default="input")
    args = parser.parse_args()
    run(args.held_index,args.xs_anchor)
