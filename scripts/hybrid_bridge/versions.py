"""Additional fixed restorations. A label or a missing checkpoint is never inferred."""

import io
import json
from pathlib import Path

import numpy as np
import torch
from torch.nn import functional as F

from hyb_Dbranch_handoff.src import eq_m2
from scripts.extension import v4_8_infer_dev_gpu as phase
from scripts.extension.branch_p import apply_branch_p
from scripts.extension.mask import compute_separator_mask
from scripts.extension.mix import mix_complementary_stft
from scripts.extension.run_hybrid_v3_dev import _apply_peq_branch
from scripts.extension.xband_crossover import apply_xband_crossover

from .__main__ import read_wav
from .assets import sha
from .engine import SR, STRENGTHS, audio

HEAD_SHA = "868b5dc743f7d45027de211c902de059dda628b0bcbd0de48c475f2cdbcccb34"
STEMS = json.loads(Path(__file__).with_name("stems.json").read_text())
LABELLED = ("v2_pa1", "v3_label")
PHASE = ("v4_7c", "v4_8_local", "v4_8_global")
EXTRA = ("A0", *LABELLED, *PHASE)
FALLBACK = {"real", "clip", "small", "big", "mix"}
KNOWN = FALLBACK | {
    "xband",
    "mud",
    "vocal",
    "warm",
    "boom",
    "bright",
    "dark",
    "airy",
    "clarity",
    "mic",
    "comp",
    "punch",
    "volume",
    "stereo",
}


def global_head(path, device):
    raw = path.read_bytes()
    if sha(raw) != HEAD_SHA:
        raise ValueError("Wrong Global head for V4-8")
    net = phase.GlobalClipPhaseHead()
    net.load_state_dict(
        torch.load(io.BytesIO(raw), map_location="cpu", weights_only=True)["state_dict"],
        strict=True,
    )
    return net.eval().to(device)


def variants(parents):
    """Feed each original float signal to both independent D028 calls."""
    for name, raw in parents.items():
        base = audio(raw)
        yield name, base
        for suffix, mode in STRENGTHS.items():
            yield (
                name + "_" + suffix,
                audio(eq_m2.restore(base.copy(), mode, SR), base.shape[-1]),
            )


def route(name, tags, gain):
    if name not in LABELLED or not tags or not set(tags) <= KNOWN or not np.isfinite(gain):
        raise ValueError("Missing or invalid degradation metadata")
    tags = set(tags)
    if tags & FALLBACK or (name == "v2_pa1" and tags & {"xband", "mud"}):
        return "S"
    if gain > 24:
        return "S_guard"
    if "xband" in tags:
        return "xband_crossover"
    if "vocal" in tags:
        return "vocal_mask_P"
    return "full_mix_P" if name == "v2_pa1" else "peq_P"


def labelled(x, s, tags, sid, stems):
    """PA1 and V3-C minphase no-joint, before the historical PCM16 file write."""
    x = audio(x).T.copy()
    s = audio(s, len(x)).T.copy()

    def rms(a):
        return np.sqrt(np.mean(a.astype(np.float64) ** 2))

    gain = float(20 * np.log10((rms(s) + 1e-9) / (rms(x) + 1e-9)))
    trace = {"gain_db": gain, "stems": {}}
    parents = {}
    mask = None
    for name in LABELLED:
        action = route(name, tags, gain)
        trace[name] = action
        if action in ("S", "S_guard"):
            y = s
        elif action == "xband_crossover":
            y, _ = apply_xband_crossover(x, s, sr=SR, eq_clamp_db=18.0, eq_phase="minphase")
        else:
            if name == "v2_pa1":
                y, _ = apply_branch_p(x, s, sr=SR)
            else:
                y = _apply_peq_branch(x, s, SR, "minphase")
            if action == "vocal_mask_P":
                if mask is None:
                    parts = []
                    for stem in ("voc", "acc"):
                        file = f"{sid}_{stem}.flac"
                        if stems is None or file not in STEMS:
                            raise ValueError(f"Verified A0 stems required for {sid}")
                        raw = (stems / file).read_bytes()
                        if sha(raw) != STEMS[file]:
                            raise ValueError(f"Wrong stem {file}")
                        trace["stems"][file] = STEMS[file]
                        parts.append(read_wav(raw, len(s)).T)
                    mask = compute_separator_mask(*parts, sr=SR, clamp_min=0.2, clamp_max=0.8)
                y, _ = mix_complementary_stft(y, s, mask, sr=SR)
        parents[name] = audio(y.T, len(s))
    return parents, trace


@torch.no_grad()
def phase_versions(bridge, x, s, head=None):
    """Share the frozen V4-7c encoder. Keep each original phase rule and overlap-add."""
    device = bridge.device
    net = bridge.net
    x = audio(x)
    aligned = phase.align_teacher_to_input(x, audio(s, x.shape[1]))
    xt = torch.from_numpy(x[None]).to(device)
    st = torch.from_numpy(aligned[None]).to(device)
    rms = torch.sqrt(torch.mean(xt.float() ** 2, dim=(-2, -1)) + 1e-8)
    xx, ss, scale, stats = phase.compute_track_norm(xt, st)
    run = bridge.kit.info["run"]
    n = xx.shape[-1]
    length = round(run["config"]["chunk_sec"] * SR)
    hop = round(length * (1 - run["overlap"]))
    pad = hop if n > length else 0
    if pad:
        xx, ss = [F.pad(t, (pad, pad), mode="reflect") for t in (xx, ss)]
    length = min(length, n)
    end = xx.shape[-1] - length
    starts = list(range(0, end + 1, hop))
    if starts[-1] != end:
        starts.append(end)
    chunks = []
    for i in starts:
        a, b = xx[..., i : i + length], ss[..., i : i + length]
        c = phase.extract_7c_chunk_components(net, a, b, stats)
        feats = phase.extract_blind_window_features(
            a, b, c["z_x"], c["z_s"], c["h"], rms_x_raw=rms
        )
        chunks.append((i, feats, {k: v for k, v in c.items() if k not in ("z_x", "z_s", "h")}))
    keys = PHASE if head is not None else PHASE[:2]
    trace = {"p_rev": float(np.mean([c["p_rev"].item() for _, _, c in chunks]))}
    if head is not None:
        track = torch.cat([f for _, f, _ in chunks], dim=1)
        trace["global"] = float(torch.sigmoid(head(track))[0, 0, 0].item())
    window = torch.hann_window(length, periodic=True, device=device) if pad else 1.0
    weights = torch.zeros_like(xx[:, :1])
    accum = {k: torch.zeros_like(xx) for k in keys}
    gates = []
    for i, feats, c in chunks:
        local = phase.upsample_gate_to_stft(
            torch.sigmoid(bridge.head(feats)), c["n_frames"], bridge.bands
        )
        gates.append(local.mean().item())
        weights[..., i : i + length] += window
        for key, gate in zip(keys, (c["g_ph_eff"], local, trace.get("global"))):
            accum[key][..., i : i + length] += phase.synth_chunk(net, c, gate, device) * window
    trace["local"] = float(np.mean(gates))
    out = {}
    for k, y in accum.items():
        wave = (y / weights.clamp(min=1e-6))[0, :, pad : pad + n] * scale.reshape(-1)[0]
        out[k] = audio(wave.cpu().numpy(), n)
    return out, trace
