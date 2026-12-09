"""Measure the frozen v3 router on the six preregistered Confirm clipping outliers."""
import argparse
import json
from pathlib import Path

import numpy as np
import torch

from scripts.extension.v4_alignment import align_teacher_to_input
from scripts.extension.v5_core import V5BlindRouteNet
from scripts.extension.v5_lock_confirm import OUT, ROOT, sha256
from scripts.extension.v5_w1_rms import audio

SOURCES = {"1134121", "1484137"}


def run(staged, embedded_manifest, output):
    protocol = json.loads((OUT / "protocol.json").read_text())
    selection = protocol["selection"]
    wanted = [r for r in selection if r["source_id"] in SOURCES and "clip" in r["degradations"]]
    assert len(wanted) == 6
    manifest = json.loads(embedded_manifest.read_text())
    if [(r["sample_id"], r["source_id"]) for r in manifest] != [(r["sample_id"], r["source_id"]) for r in selection]:
        raise ValueError("Archive and locked manifest disagree")
    archive_protocol = embedded_manifest.parent / "protocol.json"
    if json.loads(archive_protocol.read_text()) != protocol:
        raise ValueError("Archived protocol differs from the tracked protocol")
    recorded = {r["sample_id"]: r for r in manifest}
    ck = protocol["checkpoints"]["blind_route_v3"]
    checkpoint = ROOT / ck["path"]
    if sha256(checkpoint) != ck["sha256"]:
        raise ValueError("Incorrect v3 checkpoint")
    data = torch.load(checkpoint, map_location="cpu", weights_only=True)
    cfg = data["inference_config"]
    if [cfg["u_deadzone_lo"], cfg["u_deadzone_hi"]] != protocol["inference"]["v3_deadzone"]:
        raise ValueError("Unexpected routing thresholds")
    model = V5BlindRouteNet(hop=cfg["hop"], gate_bias_init=cfg["gate_bias_init"],
                            gamma_init_hi=cfg["gamma_init_hi"], u_deadzone_lo=cfg["u_deadzone_lo"],
                            u_deadzone_hi=cfg["u_deadzone_hi"], use_iter_gamma=False).eval()
    model.load_state_dict(data["model"], strict=True)
    scores = json.loads((OUT / "spectral.json").read_text())
    clip = {(r["sample_id"], r["arm"]): r["errors"]["clip"] for r in scores if "clip" in r["errors"]}
    pq = json.loads((OUT / "pq.json").read_text())
    if pq["ids"] != [r["sample_id"] for r in selection]:
        raise ValueError("PQ order differs")
    delta_pq = dict(zip(pq["ids"], np.subtract(pq["scores"]["blind_route_v3"], pq["scores"]["A0"]), strict=True))
    records = []
    for row in wanted:
        sid = row["sample_id"]
        src = recorded[sid]
        def signal(arm):
            p = staged / arm / Path(src["paths"][arm]).name
            return audio(p, src["frames"], src["sha256"][arm]).T.copy()
        x, s = signal("input"), signal("A0")
        aligned = align_teacher_to_input(x, s, max_lag=512)
        with torch.inference_mode():
            _, diag = model.forward_track(torch.from_numpy(x)[None], torch.from_numpy(aligned)[None],
                                          chunk_sec=8.0, overlap_ratio=0.5)
        records.append(dict(sample_id=sid, source_id=row["source_id"], u_loc=float(diag["u_loc_mean"]),
                            u_eff=float(diag["u_eff_mean"]), clip_error_a0=clip[sid, "A0"],
                            clip_error_v3=clip[sid, "blind_route_v3"], delta_pq=float(delta_pq[sid])))
        print(sid,records[-1]["u_loc"],records[-1]["u_eff"],flush=True)
    def contribution(sid):
        return clip[sid,"blind_route_v3"] - clip[sid,"A0"]
    all_clip = [r["sample_id"] for r in selection if "clip" in r["degradations"]]
    outlier_sum = sum(contribution(r["sample_id"]) for r in records)
    total_sum = sum(map(contribution,all_clip))
    result = dict(cohort="Locked Confirm", n_clips=len(all_clip), outliers=len(records),
                  input_manifest_sha256=sha256(embedded_manifest), checkpoint_sha256=ck["sha256"],
                  protocol_sha256=sha256(archive_protocol), checkout_protocol_sha256=sha256(OUT / "protocol.json"), torch_version=str(torch.__version__),
                  diagnostics="Unweighted mean of chunk-level means from the canonical 8 s / 50% OLA forward_track.",
                  fraction_of_signed_total_clip_error_delta=outlier_sum/total_sum,
                  better_pq=sum(r["delta_pq"]>0 for r in records), results=records)
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")


if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--staged",type=Path,required=True)
    cli.add_argument("--manifest",type=Path,required=True)
    cli.add_argument("--out",type=Path,default=OUT.parent/"plan_followup/w5.json")
    args=cli.parse_args()
    torch.set_num_threads(2)
    run(args.staged,args.manifest,args.out)
