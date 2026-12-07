"""Restore one mono/stereo 44.1 kHz WAV of up to 30 seconds without a label."""
import argparse
import json
import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import soundfile as sf
import torch

from guided_eq_dev import ROOT, RATE, finish, rms_match
from guided_parametric_eq import design, render


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--variant", choices=("P1", "P2"), default="P1")
    parser.add_argument("--sonicmaster-wav", type=Path, help="Use a cached fixed-prompt reference.")
    args = parser.parse_args()
    x, rate = sf.read(args.input, always_2d=True)
    if rate != RATE or not 0 < len(x) <= RATE * 30 or x.shape[1] not in (1, 2):
        parser.error("Expected mono or stereo 44.1 kHz WAV, at most 30 seconds.")
    if args.output.exists():
        parser.error("Output must be a new file path.")
    if x.shape[1] == 1:
        x = np.repeat(x, 2, axis=1)
    torch.set_num_threads(1)
    with TemporaryDirectory(dir=args.output.resolve().parent) as work:
        ref = args.sonicmaster_wav
        if ref is None:
            ref = Path(work) / "sonicmaster.wav"
            subprocess.run([
                str(ROOT / "tmp/stem_env/Scripts/python.exe"),
                str(ROOT / "scripts/pa1_audio_router/make_s.py"),
                str(args.input.resolve()), str(ref)
            ], cwd=ROOT, env={**os.environ, "HF_HUB_OFFLINE": "1"}, check=True)
        s, ref_rate = sf.read(ref, always_2d=True)
        if ref_rate != RATE or s.shape[1] != 2:
            parser.error("Reference must be stereo 44.1 kHz.")
        frames = min(len(x), len(s))
        x, s = x[:frames], s[:frames]
        u = rms_match(x,s)
        params, cost, _ = design(u,s,RATE)[args.variant]
        eq, response = render(u,params,RATE)
        output, stages = finish(eq,s)
        sf.write(args.output, np.clip(output,-1,1), RATE, subtype="PCM_16")
    print(json.dumps({"frames": frames, "variant": args.variant, "cost": cost,
                      "response_peak_db": response["max_abs_response_db"], **stages}))


if __name__ == "__main__":
    main()
