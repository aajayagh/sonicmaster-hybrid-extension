
"""Train and render one C3e fold against the private C3 crop dataset."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

import numpy as np
import torch

from scripts.extension import v5_c3c_probe as probe
from scripts.extension.v4_losses import MultiResSTFTLoss


def sha(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file,"sha256").hexdigest()


def crop_path(meta, base, row, clean=False):
    source = row["source_id"]
    entry = meta["sources"][source]
    group = base / f"s{entry['shard']}"
    if clean:
        return group/"clean"/f"{source}.npy",entry["sha256"]
    return group/"clips"/f"{row['sample_id']}.npz",row["sha256"]


def verify(input_file, expected):
    if sha(input_file) != expected:
        raise ValueError(f"Crop hash mismatch: {input_file.name}")


def make_train_mount(meta, base, fold, degradation):
    work = Path("/kaggle/temp/c3e-fit-crops")
    for name in ("clips","clean"):
        (work/name).mkdir(parents=True,exist_ok=True)
    partitions = {}
    held_out = set(fold["held_out_sources"])
    for name, sources in (("train_rows",fold["inner_fit_sources"]),("val_rows",fold["inner_validation_sources"])):
        chosen = set(sources)
        assert not chosen.intersection(held_out)
        rows = [r for r in meta["train_rows"] if r["source_id"] in chosen]
        assert len(rows) == len(chosen)*7
        partitions[name] = [{**row,"degradation_types":degradation[row["sample_id"]]} for row in rows]
        for row in rows:
            item, expected = crop_path(meta,base,row)
            verify(item,expected)
            (work/"clips"/item.name).symlink_to(item)
            clean, expected_clean = crop_path(meta,base,row,clean=True)
            target = work/"clean"/clean.name
            if not target.exists():
                verify(clean,expected_clean)
                target.symlink_to(clean)
    (work/"pilot_meta.json").write_text(json.dumps(partitions))
    return work


def mid_side(wave):
    mid = wave.mean(dim=-2)
    side = (wave[0] - wave[1]) * .5
    return (side.square().mean()/(mid.square().mean()+1e-12)).log1p().item()


def differences(left, right):
    return [(left-right).abs().mean().item(),
            ((left-right).square().mean()/(right.square().mean()+1e-12)).log1p().item(),
            abs(mid_side(left)-mid_side(right))]


def blind_features(x,s,p,y,chunks,normalized):
    numerators=[np.array(chunk["weighted_numerators"])[:,0,1,:].sum() for chunk in chunks]
    weights=[np.array(chunk["denominators"])[:,0,:].sum() for chunk in chunks]
    control=float(sum(numerators)/max(sum(weights),1e-12))
    quiet=(x.unfold(-1,2048,512).square().mean((0,2))<1e-6).float().mean().item()
    transient=(x[:,1:]-x[:,:-1]).abs().mean().item()
    return {"R0":[control],"R1":normalized,"R2":differences(p,s),"R3":differences(y,s),
            "extra":[quiet,transient]}


def held_out_render(roster, base, meta, fold, checkpoint, actions):
    pack = torch.load(checkpoint,map_location="cpu",weights_only=True)
    cfg=pack["inference_config"]
    model = probe.core.V5BlindRouteNet(**{k:cfg[k] for k in
        ("hop","gate_bias_init","fixed_gamma_one","u_deadzone_lo","u_deadzone_hi")})
    model.load_state_dict(pack["model"],strict=True)
    model.infer_gamma_override=1.0
    model.cuda().eval()
    original, instrumented = probe.instrument()
    model._decode_blind_route = instrumented.__get__(model)
    features = []
    hook = model.utility_net.in_norm.register_forward_hook(
        lambda *_args: features.append(_args[-1].detach().cpu()) and None)
    loss = MultiResSTFTLoss().cuda()
    out = Path("/kaggle/working/oof")
    out.mkdir(exist_ok=True)
    trace = out/"clips.jsonl"
    with trace.open("w",encoding="utf8") as destination,torch.inference_mode():
        for ordinal,row in enumerate(roster,1):
            sid=row["sample_id"]
            clip_path,clip_sha=crop_path(meta,base,row)
            clean_path,clean_sha=crop_path(meta,base,row,clean=True)
            verify(clip_path,clip_sha)
            verify(clean_path,clean_sha)
            with np.load(clip_path,allow_pickle=False) as saved:
                x,s=(torch.from_numpy(saved[name].astype("float32")).cuda() for name in ("x","s"))
            clean=torch.from_numpy(np.load(clean_path,allow_pickle=False).astype("float32")).cuda()
            assert x.shape==s.shape==clean.shape and len(x)==2
            features.clear()
            _, waves, _gains, ola, _forward=probe.render(model,x[None],s[None],original,False,True)
            p=torch.from_numpy(waves["predictive"].T).cuda()
            y=torch.from_numpy(waves["111"].T).cuda()
            radar_features=torch.cat(features,dim=1).mean((0,1,2)).tolist()
            selected={"A0":s}
            selected.update({key:torch.from_numpy(waves[key].T).cuda() for key in actions if key!="A0"})
            def rendered_loss(w):
                pcm=probe.roundtrip(np.clip(w.T.cpu().numpy(),-1,1),"PCM_16")
                return float(loss(torch.from_numpy(pcm.T.copy())[None].cuda(),clean[None]))
            risks={key:rendered_loss(w) for key,w in selected.items()}
            record=dict(sample_id=sid,source_id=row["source_id"],fold=fold["fold"],
                        losses=risks,features=blind_features(x,s,p,y,model.measurements,radar_features),ola=ola)
            print(json.dumps(record,allow_nan=False),file=destination,flush=True)
            if ordinal%20==0 or ordinal==len(roster):
                print(f"OOF {ordinal}/{len(roster)}",flush=True)
    hook.remove()


def main():
    contract=json.loads(Path("fold_contract.json").read_text(encoding="utf8"))
    fold=contract["fold"]
    candidates=list(Path("/kaggle/input").rglob("clean_meta.json"))
    manifest,=[path for path in candidates if sha(path)==contract["crop_manifest_sha256"]]
    meta=json.loads(manifest.read_text(encoding="utf8"))
    assert meta["split_sha256"]==contract["split_sha256"]
    base=manifest.parent
    work=make_train_mount(meta,base,fold,contract["degradations"])
    options={**os.environ,"SC203_PILOT_DIR":str(work),"SC203_CLEAN_RADAR":"1"}
    for entry in ("c3e_radar.py","c3e_stage2.py"):
        print(f"Starting {entry}",flush=True)
        subprocess.run([sys.executable,"-u",entry],env=options,check=True)
    expected=set(fold["held_out_sources"])
    rows=[row for row in meta["train_rows"] if row["source_id"] in expected]
    assert len(rows)==588 and {r["source_id"] for r in rows}==expected
    model=Path("/kaggle/working/out/c3e_stage2/best.pt")
    held_out_render(rows,base,meta,fold,model,contract["actions"])
    output=Path("/kaggle/working/oof")
    (output/"receipt.json").write_text(json.dumps({
        "fold":fold,"checkpoint_sha256":sha(model),"split_sha256":contract["split_sha256"],
        "crop_manifest_sha256":contract["crop_manifest_sha256"],"clips":588,
        "output_sha256":sha(output/"clips.jsonl"),
    },indent=2),encoding="utf8")


if __name__=="__main__":
    main()
