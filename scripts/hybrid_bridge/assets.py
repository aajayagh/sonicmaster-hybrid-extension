"""Read only the two D028 controllers and the pinned V4-8 A1 replay kit."""

import base64
import hashlib
import io
import json
import re
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[2]
HANDOFF = ROOT / "hyb_Dbranch_handoff"
REPLAY = ROOT / "artifacts/10_extension/v4/confirm_1960_a1/v48_a1_replay_backup.zip"
REPLAY_SHA = "4d4774bcdc718f2a5a88e81bc80b201d1db2cdbe81009a2e78c40ad231bd4c5a"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def pcm_sha(stereo):
    """Hash channel-first audio as interleaved little-endian float32, without WAV metadata."""
    if stereo.ndim != 2 or stereo.shape[0] != 2:
        raise ValueError("Expected two channels")
    return sha(np.ascontiguousarray(stereo.T, dtype="<f4").tobytes())


def controllers(dst):
    """Git ignores .pt files. Read literals only. Never import the Kaggle worker."""
    worker = (HANDOFF / "workers/D028E_worker.py").read_text(encoding="utf-8")
    manifest = json.loads((HANDOFF / "weights/manifest.json").read_text())["weights"]
    checks = {}
    for key, name in [("EQ", "eq_models.pt"), ("M2", "master_controller.pt")]:
        item = next(r for r in manifest if r["file"] == "weights/" + name)
        match = re.search(rf"^{key}_CHECKPOINT_B64='([A-Za-z0-9+/=]+)'$", worker, re.M)
        if not match:
            raise ValueError(f"Missing embedded checkpoint {key}")
        raw = base64.b64decode(match[1], validate=True)
        if len(raw) != item["bytes"] or sha(raw) != item["sha256"]:
            raise ValueError(f"Checkpoint mismatch for {name}")
        with (dst / name).open("xb") as f:
            f.write(raw)
        checks[name] = sha(raw)
    return checks


class Replay:
    def __init__(self, path=REPLAY):
        raw = path.read_bytes()
        if sha(raw) != REPLAY_SHA:
            raise ValueError("V4-8 replay ZIP checksum mismatch")
        with ZipFile(io.BytesIO(raw)) as z:
            prefix = "v48_a1_replay/"
            self.info = json.loads(z.read(prefix + "lock.json"))
            self.assets = {}
            for name, expected in self.info["files"].items():
                b = z.read(prefix + name)
                if sha(b) != expected:
                    raise ValueError(f"Bad asset {name}")
                if name.startswith("scripts/"):
                    local = (ROOT / name).read_bytes()
                    if local.replace(b"\r\n", b"\n") != b.replace(b"\r\n", b"\n"):
                        raise ValueError(f"Code differs from V4-8 replay kit in {name}")
                else:
                    self.assets[name] = b

    def load(self, name):
        return torch.load(
            io.BytesIO(self.assets["weights/" + name]), map_location="cpu", weights_only=True
        )
