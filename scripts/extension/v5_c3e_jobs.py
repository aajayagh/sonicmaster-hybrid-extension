
"""Build source-disjoint C3e fold notebooks and run only after the C3d gate."""
from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import time
import zlib

import numpy as np

from scripts.extension.v5_c3c_harm import read,write_json

RUN=Path("artifacts/10_extension/v5/post_c3b/r04")
OWNER="maitvng"
CROPS=f"{OWNER}/sc203-v5-c3-clean-5s"
VAL_FILE="artifacts/v36/val/val_manifest.csv"
VAL_SHA="ac207a3d740ec1bd94a3d44cec6859c805d5b983973f5b7cc4c7ed9a6b20ca2b"
CROP_SHA="f8eed7fae9d79554a1b1a8c624749d347b6e33d292d73e399e418db184a1f607"
SPLIT_REVISION="32848d1"
EXT=Path("scripts/extension")
JOBS=Path("tmp/c3e_jobs")
SOURCES=("v5_core","v4_models","v4_8_phase_utility","v4_alignment","v4_losses",
         "v5_c3c_probe","v5_c3c_harm","v5_c3e_worker")


def arm_choices(screen):
    outcomes=screen["comparisons"]
    passed=lambda key: all(outcomes[key][item] is True for item in ("effect_pass","pq_pass","fad_pass"))
    if passed("O2_vs_O1"):
        return ["A0", *[f"{i:03b}" for i in range(8)]]
    if passed("O1_vs_M0"):
        return ["A0","111"]
    return []


def roster():
    path = Path(VAL_FILE)
    raw = path.read_bytes() if path.is_file() else subprocess.check_output(
        ["git", "show", f"{SPLIT_REVISION}:{VAL_FILE}"],
    )
    if hashlib.sha256(raw).hexdigest()!=VAL_SHA:
        raise ValueError("C3e degradation manifest hash mismatch")
    return {r["sample_id"]:r["degradations_specifics"].replace(";","|")
            for r in csv.DictReader(io.StringIO(raw.decode("utf8")))}


def train_scripts():
    base=["--dry-run","--ds-slug",CROPS,"--seed","20261201"]
    subprocess.run([sys.executable,str(EXT/"v5_kaggle_train_stage1_u.py"),*base],check=True)
    subprocess.run([sys.executable,str(EXT/"v5_kaggle_train_blind_route.py"),*base,
        "--out-name","c3e_stage2","--mounted-clean-radar","--stage2-epoch","6",
        "--lambda-ms","0.75","--lambda-g","0.002","--local-comp-eta","0.8",
        "--gamma-init-hi","1.2657","--gamma-lr-mult","5.0"],check=True)
    root=Path("artifacts/10_extension/v5")
    radar=(root/"kaggle_kernel_v5_stage1_u/train_stage1_u.py").read_text(encoding="utf8")
    stage2=(root/"kaggle_kernel_c3e_stage2/train_v5_blind_route.py").read_text(encoding="utf8")
    # Keep the generated C3 trainer unchanged except for finding the radar
    # in the same job and checking this fold's inner fit and calibration sizes.
    source='Path("/kaggle/input").rglob("clean_radar.json")'
    assert stage2.count(source)==1 and stage2.count("(2940, 560, 560)")==1
    stage2=stage2.replace(source,'Path("/kaggle/working/out").rglob("clean_radar.json")')
    stage2=stage2.replace("(2940, 560, 560)","(2016, 336, 336)")
    return radar,stage2


def package(actions):
    records=read(RUN/"c3e/folds.json")
    degradation=roster()
    radar,stage2=train_scripts()
    files={str(EXT/(name+".py")).replace("\\","/"):(EXT/(name+".py")).read_text(encoding="utf-8-sig") for name in SOURCES}
    attr="scripts/neural_codec_bypass/fallback_attributes.py"
    files[attr]=Path(attr).read_text(encoding="utf8")
    files.update({"c3e_radar.py":radar,"c3e_stage2.py":stage2})
    jobs=[]
    for fold in records["folds"]:
        fit=fold["fit_sources"]
        calibration=sorted(np.random.default_rng(142+fold["fold"]).choice(fit,size=48,replace=False).tolist())
        fold={**fold,"inner_fit_sources":sorted(set(fit)-set(calibration)),"inner_validation_sources":calibration}
        covered=(*fit,*fold["held_out_sources"])
        contract=dict(fold=fold,split_sha256=records["split_sha256"],crop_manifest_sha256=CROP_SHA,actions=actions,
                      degradations={f"{source}_deg{i}":degradation[f"{source}_deg{i}"] for source in covered for i in range(1,8)})
        payload={**files,"fold_contract.json":json.dumps(contract)}
        encoded=base64.b64encode(zlib.compress(json.dumps(payload).encode(),9)).decode()
        code=f"""import base64,json,os,runpy,sys,zlib
from pathlib import Path
root=Path('/kaggle/temp/sc203-v5-c3e')
for name,value in json.loads(zlib.decompress(base64.b64decode({encoded!r}))).items():
    path=root/name
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(value,encoding='utf8')
os.chdir(root)
sys.path.insert(0,str(root))
runpy.run_module('scripts.extension.v5_c3e_worker',run_name='__main__')
"""
        slug=f"sc203-v5-c3e-r04-fold{fold['fold']}-v1"
        folder=JOBS/slug
        folder.mkdir(parents=True,exist_ok=True)
        compile(code, str(folder/"kernel.py"),"exec")
        if len(code.encode())>=900_000:
            raise ValueError(f"Fold notebook exceeds script size limit: {slug}")
        (folder/"kernel.py").write_text(code,encoding="utf8")
        write_json(folder/"kernel-metadata.json",dict(id=f"{OWNER}/{slug}",title=slug,code_file="kernel.py",
            language="python",kernel_type="script",is_private=True,enable_gpu=True,enable_tpu=False,
            enable_internet=False,dataset_sources=[CROPS],kernel_sources=[],competition_sources=[]))
        write_json(folder/"fold_contract.json",contract)
        jobs.append(folder)
    return jobs


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare-only",action="store_true")
    args=parser.parse_args()
    if args.prepare_only:
        jobs=package(["A0","111"])
        print(f"{len(jobs)} notebooks validated locally",flush=True)
        return
    while True:
        paths=[RUN/"c3d/decision_screen.json",RUN/"c3d_spectral/decision_screen.json"]
        report=next((p for p in paths if p.is_file()),None)
        if report is not None:
            break
        time.sleep(35)
    actions=arm_choices(read(report))
    if not actions:
        write_json(RUN/"c3e/stage_status.json",{"state":"not_started","reason":"C3d improvement and perceptual gates did not pass"})
        print("C3e gated by C3d results",flush=True)
        return
    package(actions)
    write_json(RUN/"c3e/stage_status.json",{"state":"packaged","actions":actions,
              "reason":"Fold artifacts ready for owner-account submission"})
    print(f"C3e notebooks prepared for actions {actions}",flush=True)


if __name__=="__main__":
    main()
