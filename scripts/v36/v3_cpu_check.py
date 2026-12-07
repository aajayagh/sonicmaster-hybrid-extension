"""Independent CPU check of the frozen v3 decoder and archived Dev scoring path."""

import csv
import json
import os
import subprocess
import sys
from pathlib import Path

from scripts.v36 import inference as inf
from scripts.v36.dev_infer import MANIFEST, ROOT, STAGE, extract, save


def run():
    os.environ["USE_TF"] = "0"
    subprocess.run(
        [
            sys.executable,
            "-m",
            "pip",
            "install",
            "-q",
            "--disable-pip-version-check",
            "librosa==0.11.0",
            "scikit-image==0.25.2",
        ],
        check=True,
    )
    import torch
    from scripts.extension.eval_dev import logmel
    from scripts.extension.v4_runtime import spectral_scores

    torch.set_num_threads(3)
    ten = sorted(json.loads(MANIFEST.read_text()), key=lambda r: r["sample_id"])[:10]
    selected = ten[:1]
    ids = {r["sample_id"] for r in ten}
    extract("dev", selected, ids)
    extract("a0", selected, ids)
    r = selected[0]
    sid = r["sample_id"]
    n = r["frames"]
    clean = inf.array(STAGE / (r["source_id"] + "_clean.wav"), n)
    x = inf.array(STAGE / (sid + "_input.wav"), n)
    s = inf.array(STAGE / (sid + "_A0.wav"), n)
    model = inf.load_v3(device="cpu")
    y, radar, diff = inf.hybrid(model, x, s, check_chunk=True)
    path = Path("/kaggle/temp/v36-cpu-v3.flac")
    meta = inf.write_audio(path, y)
    ssim, kl = spectral_scores(logmel(clean.mean(1)), inf.array(path, n).T)
    f = ROOT / "artifacts/10_extension/v5/matched_dev_v5_blind_route_v3/per_sample.csv"
    old = next(row for row in csv.DictReader(f.open()) if row["sample_id"] == sid)
    result = {
        "sample_id": sid,
        "source_id": r["source_id"],
        "backend": "cpu",
        "torch": str(torch.__version__),
        "v3_sha256": inf.V3,
        "radar_sha256": inf.RADAR,
        "chunk_max_abs": diff,
        "chunk_lt_1e_4": diff < 1e-4,
        "ssim": float(ssim),
        "delta_ssim_vs_archived": float(ssim) - float(old["ssim"]),
        "kl1000": float(kl),
        "delta_kl1000_vs_archived": float(kl) - float(old["kl1000"]),
        "radar": radar,
        "output": meta,
    }
    save(Path("/kaggle/working/v3_cpu_check.json"), result)


if __name__ == "__main__":
    run()
