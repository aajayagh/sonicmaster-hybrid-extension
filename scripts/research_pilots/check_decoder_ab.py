"""Verify listening exports and measure reconstruction after RMS matching."""
import json
import argparse
from pathlib import Path

import numpy as np
import soundfile as sf

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("root", nargs="?", type=Path, default=Path("outputs/decoder_head_pilot"))
root = parser.parse_args().root
keys = json.loads((root / "key.json").read_text())
scores = {}
for sid, mapping in keys.items():
    reference, rate = sf.read(root / f"{sid}_ref.wav", always_2d=True)
    scores[sid] = {}
    for label, variant in mapping.items():
        candidate, sr = sf.read(root / f"{sid}_{label}.wav", always_2d=True)
        assert candidate.shape == reference.shape and sr == rate == 44100
        assert np.isfinite(candidate).all() and np.max(np.abs(candidate)) < 0.98
        assert np.isclose(np.mean(candidate**2), np.mean(reference**2), rtol=1e-3)
        scores[sid][variant] = np.mean(abs(candidate-reference)) / np.mean(abs(reference))
(root / "rms_matched_relative_mae.json").write_text(json.dumps(scores, indent=2))
print(json.dumps(scores, indent=2))
