"""Frozen B0 front end, matched mixer and local counterfactual labels."""
import hashlib
import json
from pathlib import Path
from typing import NamedTuple

import numpy as np
import torch
import torch.nn.functional as F

from .v4_models import compute_track_norm, stft_ms, lr_to_ms, istft_ms, ms_to_lr
from .v5_core import V5BlindRouteNet, extract_standalone_blind_features, upsample_gate_to_stft

ROOT = Path("artifacts/10_extension/v5/clean_retrain")
CHECK = ROOT / "learned/out/c4_v3_learned/best.pt"


def checked(path, sha):
    if hashlib.sha256(path.read_bytes()).hexdigest() != sha:
        raise ValueError(f"Hash mismatch {path}")
    return path


def manifest():
    split = checked(ROOT/"clean_splits.json", "3eb2470cd817cd0c0a2e2dbad953f6fe744a356ff510bdc9700525d26b954669")
    meta = checked(ROOT/"clean_meta.json", "f8eed7fae9d79554a1b1a8c624749d347b6e33d292d73e399e418db184a1f607")
    data = json.loads(meta.read_text())
    groups = json.loads(split.read_text())
    for group, count in (("train", 420), ("val", 80)):
        sources = set(groups[group+"_sources"])
        rows = data[group+"_rows"]
        expected = {(s, f"{s}_deg{i}") for s in sources for i in range(1,8)}
        assert len(sources)==count and len(rows)==7*count
        assert {(r["source_id"],r["sample_id"]) for r in rows} == expected
    assert not set(groups["train_sources"]).intersection(groups["val_sources"])
    return data


def crop(root, data, row, device):
    src, sid = row["source_id"], row["sample_id"]
    info = data["sources"][src]
    folder = root / f"s{info['shard']}"
    clean = np.load(checked(folder/"clean"/(src+".npy"), info["sha256"]))
    with np.load(checked(folder/"clips"/(sid+".npz"), row["sha256"])) as a:
        return tuple(torch.as_tensor(t, device=device, dtype=torch.float32)[None] for t in (a["x"], a["s"], clean))


class Parts(NamedTuple):
    x: torch.Tensor
    p: torch.Tensor
    s: torch.Tensor
    g: torch.Tensor
    residual: torch.Tensor
    u: torch.Tensor
    loc: torch.Tensor


def mix(b, um, up):
    def magnitude(z):
        return torch.sqrt(z.real**2 + z.imag**2 + 1e-12)
    mp, ms = magnitude(b.p), magnitude(b.s)
    gm = b.g + um * (1-b.g)
    v = (1-up)*(b.p/mp) + up*(b.s/ms)
    return ((1-gm)*mp+gm*ms)*(v/torch.sqrt(v.real**2+v.imag**2+1e-6)) + b.residual


def audio(z, n):
    return ms_to_lr(istft_ms(z, length=n, n_fft=2048, hop=512))


def effect(a, b, total):
    delta = (a+b)/2
    weight = delta.abs()/total.clamp_min(1e-10)
    return (delta>0).float(), torch.where(a*b<0, weight*.25, weight)


@torch.no_grad()
def labels(pool, b, c):
    errors = torch.stack([pool((mix(b,m,p)-c).abs().square().mean(1))
                          for m,p in ((0,0),(0,1),(1,0),(1,1))])
    a,d,e,f = errors
    total = errors.sum(0)
    power = sum(pool(z.abs().square().mean(1)) for z in (b.x,b.p,b.s,c))
    active = power > 1e-10
    ym,wm = effect(a-e,d-f,total)
    yp,wp = effect(a-d,e-f,total)
    return ym,wm*active,yp,wp*active,errors


class FrozenB0(V5BlindRouteNet):
    @classmethod
    def load(cls, device):
        checked(CHECK,"452376ce32f214faf1f29d8b7a7c213467c75be69ff290e9df3538d8de4e8b50")
        ck = torch.load(CHECK, map_location="cpu", weights_only=True)
        keys = ("hop","gate_bias_init","fixed_gamma_one","u_deadzone_lo","u_deadzone_hi")
        net = cls(**{k:ck["inference_config"][k] for k in keys})
        net.load_state_dict(ck["model"], strict=True)
        net.infer_gamma_override = 1.
        assert net.hop==512 and net.n_fft==2048 and not net.use_iter_gamma
        return net.eval().requires_grad_(False).to(device)

    @torch.no_grad()
    def parts(self, x, s, stats):
        # Reuse B0 encoder and override only this instance's decoder entry point.
        return super().forward_normalized(x, s, stats)

    # Mirror frozen decoder through f_w and deadzone only (v5_core.py).

    @torch.amp.autocast("cuda", enabled=False)
    def _decode_blind_route(
        self,
        h: torch.Tensor,
        z_x: torch.Tensor,
        z_s: torch.Tensor,
        x_in: torch.Tensor,
        s_in: torch.Tensor,
        raw_stats: torch.Tensor,
    ) -> Parts:

        dec = self.decoder
        bsz, n_frames, _, _ = h.shape
        hs = dec.shared_mlp(h.float())
        z_x_c = z_x.to(torch.complex64)
        z_s_c = z_s.to(torch.complex64)

        dw0_list, g_m_list, g_s_list, r_m_list, r_s_list = [], [], [], [], []
        for b_idx, (s_b, e_b) in enumerate(dec.band_slices):
            w_b = e_b - s_b
            out_b = dec.per_bin_heads[b_idx](hs[:, :, b_idx, :])
            dw0_b = 2.0 * torch.tanh(out_b[:, :, : 8 * w_b]).reshape(bsz, n_frames, w_b, 8)
            g_raw = out_b[:, :, 8 * w_b : 10 * w_b].reshape(bsz, n_frames, w_b, 2)
            g_b = torch.sigmoid(g_raw + dec.gate_bias_init)
            dw0_list.append(dw0_b)
            g_m_list.append(g_b[..., 0].transpose(1, 2))
            g_s_list.append(g_b[..., 1].transpose(1, 2))

            r_raw = 2.0 * torch.tanh(out_b[:, :, 10 * w_b : 14 * w_b]).reshape(bsz, n_frames, w_b, 4)
            zx_b = z_x_c[:, :, s_b:e_b, :]
            zs_b = z_s_c[:, :, s_b:e_b, :]
            band_rms = torch.sqrt(
                torch.maximum(
                    zx_b.abs().square().mean(dim=(1, 2), keepdim=True),
                    zs_b.abs().square().mean(dim=(1, 2), keepdim=True),
                )
                + 1e-6
            )
            r_m_b = torch.complex(r_raw[..., 0].transpose(1, 2), r_raw[..., 1].transpose(1, 2)) * band_rms.squeeze(1)
            r_s_b = torch.complex(r_raw[..., 2].transpose(1, 2), r_raw[..., 3].transpose(1, 2)) * band_rms.squeeze(1)
            r_m_list.append(r_m_b)
            r_s_list.append(r_s_b)

        dw0 = torch.cat(dw0_list, dim=2)
        g_ms = torch.stack([torch.cat(g_m_list, dim=1), torch.cat(g_s_list, dim=1)], dim=1)
        r_ms = torch.stack([torch.cat(r_m_list, dim=1), torch.cat(r_s_list, dim=1)], dim=1)

        f_w = z_x_c + dec._apply_2x2_complex(dw0, z_x_c)
        mf_raw = 2.0 * torch.tanh(dec.mf_head(hs))
        mf_sub = mf_raw.reshape(bsz, n_frames, 96, dec.n_taps_other, 8)
        dwk_bins = mf_sub[:, :, dec.subband_map, :, :]
        for tap_idx, k_off in enumerate(dec.mf_offsets):
            if abs(k_off) >= n_frames:
                continue
            if k_off < 0:
                pad_l = -k_off
                z_shifted = F.pad(z_x_c[..., : n_frames - pad_l], (pad_l, 0))
            else:
                pad_r = k_off
                z_shifted = F.pad(z_x_c[..., pad_r:], (0, pad_r))
            f_w = f_w + dec._apply_2x2_complex(dwk_bins[:, :, :, tap_idx, :], z_shifted)

        with torch.no_grad():
            rms_x_raw = torch.exp(raw_stats[:, 0].float())
            feats = extract_standalone_blind_features(x_in.float(), s_in.float(), z_x_c, z_s_c, rms_x_raw=rms_x_raw)
            self.utility_net.eval()
            u_wb = torch.sigmoid(self.utility_net(feats))
            u_loc = upsample_gate_to_stft(u_wb, n_frames=n_frames, band_map_4=self.band_map_4)
            dz_span = max(self.u_deadzone_hi - self.u_deadzone_lo, 1e-4)
            u_eff = ((u_loc-self.u_deadzone_lo)/dz_span).clamp(0,1)
        return Parts(z_x_c, f_w, z_s_c, g_ms, dec.residual_scale*(1-u_eff)*r_ms, u_eff, u_loc)

    def forward_normalized(self, x_in, s_in, raw_stats, force_identity=False):
        if force_identity:
            return x_in, {}
        b = self.parts(x_in,s_in,raw_stats)
        return audio(mix(b,b.u,b.u), x_in.size(-1)), {}
