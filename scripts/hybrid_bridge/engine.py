"""Apply the same frozen EQ_M2 to each restoration independently."""

from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import torch

from hyb_Dbranch_handoff.src import eq_m2
from scripts.extension import v4_8_a1_infer_dev_gpu as a1
from scripts.extension.blind_router import compute_blind_candidate
from scripts.extension.branch_r import estimate_lag_samples

from .assets import REPLAY_SHA, Replay, controllers

SR = 44100
# Each recipe has a single parent waveform. Half strength starts from that same parent.
PARENTS = ("input", "v3", "v4")
STRENGTHS = {"eq_m2": "EQ_M2", "eq_m2_half": "EQ_M2_HALF"}
RECIPES = {f"{base}_{tag}": (base, mode) for base in PARENTS for tag, mode in STRENGTHS.items()}
ARMS = (
    "input",
    "A0",
    "input_eq_m2",
    "input_eq_m2_half",
    "v3",
    "v3_eq_m2",
    "v3_eq_m2_half",
    "v4",
    "v4_eq_m2",
    "v4_eq_m2_half",
)


def audio(value, frames=None):
    a = np.ascontiguousarray(value, dtype=np.float32)
    if (
        a.ndim != 2
        or a.shape[0] != 2
        or a.shape[1] < SR
        or (frames is not None and a.shape[1] != frames)
        or not np.isfinite(a).all()
    ):
        raise ValueError("Expected finite stereo [2,N] at 44100 Hz, equal length, >=1 s")
    return a


def accept_v3(d):
    # Same E1-tight decision as scripts/extension/run_hybrid_v3_blind_confirm.py.
    return bool(d["guard_s"] < 0.5 and d["d_kl"] <= 1.0 and d["d_mod"] <= 0.08)


class Bridge:
    """One device per process, following the D028 module configuration contract."""

    def __init__(self, device="cpu"):
        self.device = device
        self.kit = Replay()
        with TemporaryDirectory() as stage:
            self.hashes = controllers(Path(stage))
            eq_m2.configure(device, Path(stage))
        self.hashes["replay.zip"] = REPLAY_SHA
        ckpt = self.kit.load("best.pt")
        run = self.kit.info["run"]
        cfg = a1.checkpoint_inference_config(ckpt, "v4_7c")
        if cfg != run["config"]:
            raise ValueError("V4 checkpoint and replay config disagree")
        self.net = a1.HybridV4Net("v4_7c", hop=cfg["hop"], gate_bias_init=cfg["gate_bias_init"])
        self.net.load_state_dict(ckpt["model"], strict=True)
        self.net.to(device).eval()
        self.head = a1.LocalPhaseUtilityHead()
        self.head.load_state_dict(self.kit.load("local_head.pt")["state_dict"], strict=True)
        self.head.to(device).eval()
        self.bands = a1.build_band_map_4(1025, SR).to(device)

    def v4(self, x, s, verify):
        run = self.kit.info["run"]
        aligned = a1.align_teacher_to_input(x, s)
        out, d = a1.forward_track_a1_deadzone(
            self.net,
            self.head,
            self.bands,
            torch.from_numpy(x[None]).to(self.device),
            torch.from_numpy(aligned[None]).to(self.device),
            chunk_sec=run["config"]["chunk_sec"],
            overlap_ratio=run["overlap"],
            verify_parity=verify,
        )
        if verify and not d["parity_max_abs_diff"] < 1e-4:
            raise RuntimeError("V4-7c parity check failed")
        return audio(out[0].cpu().numpy(), x.shape[1]), d

    def parents(self, x, s, verify=False):
        """Compute the two native float outputs before any D028 treatment."""
        x = audio(x)
        n = x.shape[1]
        s = audio(s, n)
        # V3 uses the native pair. Only V4 aligns its internal copy of the teacher.
        cand, d3 = compute_blind_candidate(x.T.copy(), s.T.copy(), sr=SR)
        if not all(np.isfinite(v) for v in d3.values()):
            raise ValueError("Invalid V3 diagnostics")
        use_dsp = accept_v3(d3)
        v3 = audio(cand.T, n) if use_dsp else s
        v4, d4 = self.v4(x, s, verify)
        lag, corr = estimate_lag_samples(x.T, s.T, max_lag=512)
        return {"v3": v3, "v4": v4}, dict(
            v3_source="DSP" if use_dsp else "A0",
            v3=d3,
            v4=d4,
            teacher_lag_samples=lag,
            teacher_zero_lag_corr=corr,
        )

    def run(self, x, s, verify=False):
        x = audio(x)
        arms, trace = self.parents(x, s, verify)
        bases = {"input": x, **arms}
        for key, (parent, mode) in RECIPES.items():
            arms[key] = audio(eq_m2.restore(bases[parent], mode, SR), x.shape[1])
        return arms, {**trace, "controllers": STRENGTHS.copy()}
