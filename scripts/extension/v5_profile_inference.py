"""Measure resident parameters, peak allocated GPU memory and end-to-end RTF on fixed Dev clips."""
import gc
import io
import json
import time
from pathlib import Path

import numpy as np
import soundfile as sf
import torch

from scripts.v36 import dev_infer, inference as inf


def pcm(y):
    buffer = io.BytesIO()
    sf.write(buffer, np.clip(y, -1, 1), 44100, format="WAV", subtype="PCM_16")
    buffer.seek(0)
    return sf.read(buffer, dtype="float32", always_2d=True)[0]


def profile(arm, rows):
    teacher = inf.load_teacher() if arm in ("A0", "A0+V5") else None
    model = inf.load_v3() if arm in ("V5", "A0+V5") else None
    modules = list(teacher or ()) + ([model] if model is not None else [])
    parameters = sum(p.numel() for p in {id(p): p for m in modules for p in m.parameters()}.values())
    results = []
    # First clip warms the path. Subsequent measurements include PCM conversion,
    # teacher alignment, GPU transfers and inference. Inputs are loaded before timing.
    for row in rows:
        sid, frames = row["sample_id"], row["frames"]
        x = inf.array(dev_infer.STAGE / (sid + "_input.wav"))
        reference = inf.array(dev_infer.STAGE / (sid + "_A0.wav"), frames)
        torch.cuda.synchronize()
        torch.cuda.reset_peak_memory_stats()
        start = time.perf_counter()
        s = pcm(inf.a0(teacher, x, row["prompt"]))[:frames] if teacher else reference
        output = pcm(inf.hybrid(model, x[:frames], s)[0]) if model is not None else s
        torch.cuda.synchronize()
        seconds = time.perf_counter() - start
        peak = torch.cuda.max_memory_allocated()
        if output.shape != reference.shape or not np.isfinite(output).all() or not np.any(output):
            raise ValueError("Invalid profiling waveform")
        if teacher and not np.array_equal(s, reference):
            raise ValueError(f"A0 PCM parity failed on {sid}")
        results.append(dict(sample_id=sid, seconds=seconds, peak_bytes=peak, duration=frames/44100))
    timed=results[1:]
    return dict(parameters=parameters, warmup_id=results[0]["sample_id"], samples=timed,
                rtf=sum(i["seconds"] for i in timed) / sum(i["duration"] for i in timed),
                peak_allocated_bytes=max(i["peak_bytes"] for i in timed))


def main():
    dev_infer.setup()
    rows=sorted(json.loads(dev_infer.MANIFEST.read_text()),key=lambda r:r["sample_id"])[:10]
    ids={r["sample_id"] for r in rows}
    dev_infer.extract("dev", rows, ids)
    dev_infer.extract("a0", rows, ids)
    chosen=[rows[i] for i in (0,1,7,9)]
    records={}
    for arm in ("A0","V5","A0+V5"):
        gc.collect()
        torch.cuda.empty_cache()
        records[arm]=profile(arm,chosen)
        print(arm,records[arm]["rtf"],flush=True)
    result=dict(device=torch.cuda.get_device_name(),torch=str(torch.__version__),arms=records,
                metric="Wall seconds divided by common audio duration, warm process, one clip at a time.")
    Path("/kaggle/working/cost.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")


if __name__ == "__main__":
    main()
