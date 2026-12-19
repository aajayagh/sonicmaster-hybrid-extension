"""A fixed research route. No clean targets, scores or degradation labels at inference."""

from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import torch

from hyb_Dbranch_handoff.src import eq_m2
from scripts.extension import v4_8_a1_infer_dev_gpu as a1
from scripts.extension.blind_router import compute_blind_candidate
from scripts.extension.branch_r import estimate_lag_samples
from .assets import controllers, Replay, REPLAY_SHA

SR = 44100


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

    def run(self, x, s, verify=False):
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
        arms = {"v3": v3, "v4": v4}
        for key, signal in [("d028", x), ("v3_d028", v3), ("v4_d028", v4)]:
            arms[key] = audio(eq_m2.restore(signal, "EQ_M2_HALF_FULLTRACK", SR), n)
        # Avoid waveform averaging across paths with different phase responses.
        key = "v3_d028" if use_dsp else "v4_d028"
        arms["hybrid"] = arms[key]
        lag, corr = estimate_lag_samples(x.T, s.T, max_lag=512)
        return arms, dict(
            route=key,
            v3=d3,
            v4=d4,
            teacher_lag_samples=lag,
            teacher_zero_lag_corr=corr,
            controller="EQ_M2_HALF_FULLTRACK",
        )
