"""Time the locked BS-RoFormer separator on a previously unseen cache path."""
import argparse
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

import numpy as np
import soundfile as sf

from audit import OUT, ROOT, digest, save
from scripts.extension.phase1_separator import Separator, separate_clip
from scripts.extension.branch_p import apply_branch_p
from scripts.extension.mask import compute_separator_mask
from scripts.extension.mix import mix_complementary_stft


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--sonicmaster", type=Path)
    args = parser.parse_args()
    wav = args.input.resolve()
    checkpoint = ROOT / "tmp/separator_models/model_bs_roformer_ep_317_sdr_12.9755.ckpt"
    if not checkpoint.is_file():
        parser.error("Missing locked separator checkpoint")
    with TemporaryDirectory(dir=OUT) as work_dir:
        start = perf_counter()
        separator = Separator(model_file_dir=str(checkpoint.parent), output_dir=work_dir,
                              output_format="FLAC", sample_rate=44100)
        separator.load_model(checkpoint.name)
        setup = perf_counter() - start
        vocal, accompaniment, inference = separate_clip(separator, wav, Path(work_dir), sf.info(wav).frames)
    if args.sonicmaster:
        x, rate_x = sf.read(wav, dtype="float32", always_2d=True)
        s, rate_s = sf.read(args.sonicmaster, dtype="float32", always_2d=True)
        assert rate_x == rate_s == 44100 and x.shape == s.shape == vocal.shape == accompaniment.shape
        start = perf_counter()
        p, _ = apply_branch_p(x, s, sr=rate_s)
        dsp = perf_counter() - start
        start = perf_counter()
        mask = compute_separator_mask(vocal, accompaniment, sr=rate_s, clamp_min=0.2, clamp_max=0.8)
        mixed, _ = mix_complementary_stft(p, s, mask, sr=rate_s)
        mixing = perf_counter() - start
        arms = {"S": s, "full_mix_P": p, "vocal_mask_P": mixed}
        summary = {}
        for name, output in arms.items():
            assert output.shape == x.shape and np.isfinite(output).all()
            destination = OUT / f"generic_smoke_{name}.wav"
            sf.write(destination, np.clip(output, -1, 1), rate_s, subtype="PCM_16")
            summary[name] = {"frames": len(output), "sha256": digest(destination)}
        save("generic_branch_smoke.json", {"arms": summary, "dsp_seconds": dsp, "mask_mix_seconds": mixing,
                                           "stem_input_sha256": digest(wav), "s_sha256": digest(args.sonicmaster)})
    save("separator_smoke.json", {"checkpoint_sha256": digest(checkpoint), "input_sha256": digest(wav),
                                "setup_seconds": setup, "inference_seconds": inference,
                                "vocal_shape": vocal.shape, "accompaniment_shape": accompaniment.shape})


if __name__ == "__main__":
    main()


