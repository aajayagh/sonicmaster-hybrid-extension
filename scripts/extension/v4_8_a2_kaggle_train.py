"""Push Kaggle GPU kernel for V4-8 Hướng A2: Train LocalMagUtilityHead vs GlobalMagHead alongside LocalPhaseUtilityHead.

Precomputes frozen V4-7c features + counterfactual |P| vs |S| log-magnitude targets on Pilot Train (2,800)
and Pilot Val (560) using full 5.0s clips, trains Local vs Global magnitude heads under weighted BCE, and
evaluates full waveform synthesis + stereo/bright guards on unseen Pilot Val against V4-7c and V4-8 A1 Deadzone.
"""
from __future__ import annotations

import argparse
import json
import os
import py_compile
import time
from pathlib import Path

from kaggle.api.kaggle_api_extended import KaggleApi

ROOT = Path(__file__).resolve().parents[2]


def get_api(line_idx: int = 2) -> tuple[KaggleApi, str]:
    lines = [l.strip() for l in Path("C:/Users/ADMIN/.kaggle/access_token.txt").read_text().splitlines() if l.strip()]
    os.environ["KAGGLE_API_TOKEN"] = lines[line_idx]
    api = KaggleApi()
    api.authenticate()
    return api, str(api.config_values["username"])


def _strip_local_header(src: str, extra_strip: tuple[str, ...] = ()) -> str:
    drop = {"from __future__ import annotations", *extra_strip}
    kept = [ln for ln in src.splitlines() if ln.strip() not in drop]
    return "\n".join(kept) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--account-line", type=int, default=2, help="2 = lquangnhtt")
    ap.add_argument("--ds-slug", default="aajayagh/sonicmaster-v4-pilot-5s")
    ap.add_argument("--ckpt-kernel-slug", default="lquangnhtt/sonicmaster-v4-pilot-v4-7c-run")
    ap.add_argument("--phase-kernel-slug", default="lquangnhtt/sonicmaster-v4-8-step2-pilot")
    ap.add_argument("--k-slug", default="sonicmaster-v4-8-a2-pilot")
    ap.add_argument("--epochs", type=int, default=35)
    ap.add_argument("--batch-size", type=int, default=64)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--lambda-tv", type=float, default=0.05)
    ap.add_argument("--extract-batch-size", type=int, default=8)
    ap.add_argument("--seed", type=int, default=20261130)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    k_dir = ROOT / "artifacts" / "10_extension" / "v4" / "kaggle_kernel_v4_8_a2"
    k_dir.mkdir(parents=True, exist_ok=True)

    if args.dry_run:
        owner = "dryrun"
    else:
        api, owner = get_api(args.account_line)
    ds_ref = args.ds_slug if "/" in args.ds_slug else f"{owner}/{args.ds_slug}"

    models_src = _strip_local_header((ROOT / "scripts" / "extension" / "v4_models.py").read_text(encoding="utf-8"))
    losses_src = _strip_local_header(
        (ROOT / "scripts" / "extension" / "v4_losses.py").read_text(encoding="utf-8"),
        ("from scripts.extension.v4_models import compress_stft, lr_to_ms, stft_ms",),
    )
    phase_src = _strip_local_header((ROOT / "scripts" / "extension" / "v4_8_phase_utility.py").read_text(encoding="utf-8"))

    header = (
        "from __future__ import annotations\n\n"
        "import os\n"
        'os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")\n\n'
    )

    driver = f'''
import csv, json, math, random, time, zipfile
from pathlib import Path
import numpy as np
import torch
import torch.nn.functional as F
from scipy.ndimage import uniform_filter
from scipy.stats import rankdata, spearmanr
from torch.utils.data import DataLoader, Dataset, TensorDataset

try:
    import librosa
    HAS_LIBROSA = True
except Exception:
    HAS_LIBROSA = False

try:
    from skimage.metrics import structural_similarity as sk_ssim
    HAS_SKIMAGE = True
except Exception:
    HAS_SKIMAGE = False

import torchaudio

SEED = {int(args.seed)}
random.seed(SEED)
np.random.seed(SEED)
torch.manual_seed(SEED)
torch.cuda.manual_seed_all(SEED)

DATA_WAIT_ROOT = Path("/kaggle/input")
DATA_DIR = None
for _ in range(60):
    found = list(DATA_WAIT_ROOT.rglob("pilot_meta.json"))
    if found:
        DATA_DIR = found[0].parent
        break
    time.sleep(5)
if DATA_DIR is None:
    raise RuntimeError("pilot_meta.json not found under /kaggle/input")

if not (DATA_DIR / "clips").is_dir():
    WORK_DATA = Path("/kaggle/working/pilot_data")
    WORK_DATA.mkdir(parents=True, exist_ok=True)
    for zp in DATA_DIR.glob("*.zip"):
        print(f"Extracting {{zp.name}}...", flush=True)
        with zipfile.ZipFile(zp, "r") as zf:
            zf.extractall(WORK_DATA / zp.stem)
    if (DATA_DIR / "pilot_meta.json").is_file():
        (WORK_DATA / "pilot_meta.json").write_text((DATA_DIR / "pilot_meta.json").read_text())
    DATA_DIR = WORK_DATA


def find_input_file(glob_pat: str, substr: str = "") -> Path:
    for _ in range(30):
        matches = sorted(DATA_WAIT_ROOT.rglob(glob_pat))
        if substr:
            pref = [m for m in matches if substr in str(m)]
            if pref:
                return pref[0]
        elif matches:
            return matches[0]
        time.sleep(2)
    raise RuntimeError(f"Could not find {{glob_pat!r}} ({{substr!r}}) under /kaggle/input")


CKPT_7C_PATH = find_input_file("*best.pt", "v4-7c")
PHASE_HEAD_PATH = find_input_file("local_head.pt")
print(f"Frozen V4-7c ckpt: {{CKPT_7C_PATH}}", flush=True)
print(f"Locked U_ph head  : {{PHASE_HEAD_PATH}}", flush=True)

meta = json.loads((DATA_DIR / "pilot_meta.json").read_text())
train_rows = meta["train_rows"]
val_rows = meta["val_rows"]
print(f"Pilot split sizes: train={{len(train_rows)}}, val={{len(val_rows)}}", flush=True)

N_CLIP_SAMPLES = 220500  # 5.0s -> W=10 exact 0.5s windows
REVERB_TAGS = {{"small", "big", "mix", "real"}}
BAND_MAP_4 = build_band_map_4(n_freqs=1025, sr=SR)
ARMS = ("v4_7c_default", "v4_8_a1_deadzone", "v4_8_a2_direct", "v4_8_a2_deadzone", "v4_8_a2_oracle")


def exact_auroc(y_true: np.ndarray, y_score: np.ndarray) -> float:
    yb = y_true.astype(bool)
    npos = int(yb.sum())
    nneg = int((~yb).sum())
    if npos == 0 or nneg == 0:
        return 0.5
    ranks = rankdata(y_score)
    return float((ranks[yb].sum() - npos * (npos + 1) / 2.0) / (npos * nneg))


def compute_flat2_np(x_np: np.ndarray) -> float:
    peak = float(np.max(np.abs(x_np)))
    if peak <= 0.05 or x_np.shape[-1] < 2:
        return 0.0
    dx = np.abs(x_np[:, 1:] - x_np[:, :-1])
    near = (np.abs(x_np[:, 1:]) > 0.5 * peak) & (np.abs(x_np[:, :-1]) > 0.5 * peak)
    return float(np.mean((dx < 1e-5) & near))


class PilotFull5sDataset(Dataset):
    def __init__(self, rows, data_dir: Path):
        self.rows = rows
        self.data_dir = data_dir

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, idx):
        r = self.rows[idx]
        sid = r["sample_id"]
        src = r["source_id"]
        z = np.load(self.data_dir / "clips" / f"{{sid}}.npz")
        x_np = z["x"].astype(np.float32)
        s_np = z["s"].astype(np.float32)
        c_np = np.load(self.data_dir / "clean" / f"{{src}}.npy").astype(np.float32)
        n = min(x_np.shape[-1], s_np.shape[-1], c_np.shape[-1], N_CLIP_SAMPLES)
        x_np, s_np, c_np = x_np[:, :n], s_np[:, :n], c_np[:, :n]
        if n < N_CLIP_SAMPLES:
            pad = N_CLIP_SAMPLES - n
            x_np = np.pad(x_np, ((0, 0), (0, pad)))
            s_np = np.pad(s_np, ((0, 0), (0, pad)))
            c_np = np.pad(c_np, ((0, 0), (0, pad)))
        flat2 = compute_flat2_np(x_np)
        return (
            torch.from_numpy(x_np),
            torch.from_numpy(s_np),
            torch.from_numpy(c_np),
            np.float32(flat2),
            sid,
            src,
            r["degradation_types"],
        )


@torch.no_grad()
def extract_7c_raw_batch(model: HybridV4Net, x_t: torch.Tensor, s_t: torch.Tensor) -> dict[str, torch.Tensor]:
    """Batched extraction of frozen V4-7c pre-routing tensors."""
    x_in, s_in, scale, raw_stats = compute_track_norm(x_t, s_t)
    assert s_in is not None
    n_samples = x_in.shape[-1]
    z_x = stft_ms(lr_to_ms(x_in), n_fft=model.n_fft, hop=model.hop)
    zc_x = compress_stft(z_x)
    z_s = stft_ms(lr_to_ms(s_in), n_fft=model.n_fft, hop=model.hop)
    zc_s = compress_stft(z_s)

    h = model.encoder(zc_x, zc_s, raw_stats)
    for blk in model.blocks:
        h = blk(h)

    dec = model.decoder
    bsz, n_frames, n_bands, _ = h.shape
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

    mag_p = torch.sqrt(f_w.real**2 + f_w.imag**2 + 1e-12)
    mag_s = torch.sqrt(z_s_c.real**2 + z_s_c.imag**2 + 1e-12)
    u_p = f_w / mag_p
    u_s = z_s_c / mag_s

    ph_logits = dec.phase_gate_head(hs)
    ph_seq = ph_logits.permute(0, 2, 3, 1).reshape(bsz * n_bands, 2, n_frames)
    k_sm = min(9, n_frames if n_frames % 2 == 1 else max(1, n_frames - 1))
    ph_sm = F.avg_pool1d(ph_seq, kernel_size=k_sm, stride=1, padding=k_sm // 2, count_include_pad=False)
    g_ph_band = torch.sigmoid(ph_sm.reshape(bsz, n_bands, 2, n_frames).permute(0, 2, 1, 3) + dec.gate_bias_init)
    g_ph_raw = g_ph_band[:, :, dec.band_map, :]

    cues = dec.mod_cue_extractor(z_x_c, z_s_c)
    p_rev = torch.sigmoid(dec.reverb_head(h, cues))
    gamma_bins = (0.90 * torch.sigmoid(dec.gamma_band_logits))[dec.band_map][None, None, :, None]

    ex_pow_m = z_x_c[:, 0].real**2 + z_x_c[:, 0].imag**2
    es_pow_m = z_s_c[:, 0].real**2 + z_s_c[:, 0].imag**2
    ex_hf_r = ex_pow_m[:, dec.hf_band_mask, :].sum(dim=(-2, -1)) / (ex_pow_m.sum(dim=(-2, -1)) + 1e-8)
    es_hf_r = es_pow_m[:, dec.hf_band_mask, :].sum(dim=(-2, -1)) / (es_pow_m.sum(dim=(-2, -1)) + 1e-8)
    lhr_hf = torch.log((es_hf_r + 1e-5) / (ex_hf_r + 1e-5))
    p_hf_def = torch.sigmoid(dec.hf_def_slope * (lhr_hf - dec.hf_def_tau))[:, None, None, None]
    alpha_hf = torch.sigmoid(dec.hf_def_alpha_logit)
    w_hf = alpha_hf * p_hf_def * dec.hf_band_mask[None, None, :, None].to(dtype=g_ms.dtype)
    r_ms = torch.stack([torch.cat(r_m_list, dim=1), torch.cat(r_s_list, dim=1)], dim=1)

    return {{
        "x_in": x_in,
        "s_in": s_in,
        "z_x": z_x_c,
        "z_s": z_s_c,
        "h": h,
        "mag_p": mag_p,
        "mag_s": mag_s,
        "u_p": u_p,
        "u_s": u_s,
        "g_ms": g_ms,
        "g_ph_raw": g_ph_raw,
        "p_rev": p_rev,
        "gamma_bins": gamma_bins,
        "w_hf": w_hf,
        "r_ms": r_ms,
        "residual_scale": dec.residual_scale,
        "scale": scale,
        "n_samples": torch.tensor(n_samples, device=x_t.device),
        "n_frames": torch.tensor(n_frames, device=x_t.device),
    }}


@torch.no_grad()
def synthesize_a2_arm(
    model: HybridV4Net,
    comps: dict[str, torch.Tensor],
    arm: str,
    u_ph_stft: torch.Tensor,
    u_mag_stft: torch.Tensor,
    u_oracle_stft: torch.Tensor,
) -> tuple[torch.Tensor, float, float]:
    p_rev_4d = comps["p_rev"][:, None, None, None]
    w_hf = comps["w_hf"]
    g_ms = comps["g_ms"]
    gamma = comps["gamma_bins"]
    u_ph_dz = torch.clamp((u_ph_stft - 0.25) / 0.50, 0.0, 1.0)

    if arm == "v4_7c_default":
        g_ph = 1.0 - (1.0 - comps["g_ph_raw"]) * (1.0 - p_rev_4d)
        g_m_base = g_ms + p_rev_4d * gamma * (1.0 - g_ms)
        g_m = g_m_base + w_hf * (1.0 - g_m_base)
        r_gate = (1.0 - p_rev_4d) * (1.0 - w_hf)
    elif arm == "v4_8_a1_deadzone":
        g_ph = u_ph_dz
        g_m_base = g_ms + u_ph_dz * gamma * (1.0 - g_ms)
        g_m = g_m_base + w_hf * (1.0 - g_m_base)
        r_gate = (1.0 - u_ph_dz) * (1.0 - w_hf)
    elif arm == "v4_8_a2_direct":
        g_ph = u_ph_dz
        g_m_base = g_ms + u_mag_stft * (1.0 - g_ms)
        g_m = g_m_base + w_hf * (1.0 - g_m_base)
        r_gate = (1.0 - torch.maximum(u_ph_dz, u_mag_stft)) * (1.0 - w_hf)
    elif arm == "v4_8_a2_deadzone":
        u_mag_dz = torch.clamp((u_mag_stft - 0.25) / 0.50, 0.0, 1.0)
        g_ph = u_ph_dz
        g_m_base = g_ms + u_mag_dz * (1.0 - g_ms)
        g_m = g_m_base + w_hf * (1.0 - g_m_base)
        r_gate = (1.0 - torch.maximum(u_ph_dz, u_mag_dz)) * (1.0 - w_hf)
    elif arm == "v4_8_a2_oracle":
        g_ph = u_ph_dz
        g_m_base = g_ms + u_oracle_stft * (1.0 - g_ms)
        g_m = g_m_base + w_hf * (1.0 - g_m_base)
        r_gate = (1.0 - torch.maximum(u_ph_dz, u_oracle_stft)) * (1.0 - w_hf)
    else:
        raise ValueError(f"Unknown arm: {{arm}}")

    mag_fused = (1.0 - g_m) * comps["mag_p"] + g_m * comps["mag_s"]
    u_mix = (1.0 - g_ph) * comps["u_p"] + g_ph * comps["u_s"]
    u_norm = torch.sqrt(u_mix.real**2 + u_mix.imag**2 + 1e-6)
    z_hat = mag_fused * (u_mix / u_norm) + comps["residual_scale"] * r_gate * comps["r_ms"]
    y_ms = istft_ms(z_hat, length=int(comps["n_samples"].item()), n_fft=model.n_fft, hop=model.hop)
    y_out = ms_to_lr(y_ms) * comps["scale"]
    return y_out, g_ph.mean(dim=(-3, -2, -1)), g_m.mean(dim=(-3, -2, -1))


device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
ckpt7c = torch.load(CKPT_7C_PATH, map_location="cpu", weights_only=False)
cfg7c = ckpt7c.get("inference_config", {{}})
model = HybridV4Net(
    "v4_7c",
    hop=int(cfg7c.get("hop", 512)),
    gate_bias_init=float(cfg7c.get("gate_bias_init", -1.5)),
).to(device)
model.load_state_dict(ckpt7c["model"])
model.eval()
for p in model.parameters():
    p.requires_grad_(False)

phase_head = LocalPhaseUtilityHead().to(device)
phase_head.load_state_dict(torch.load(PHASE_HEAD_PATH, map_location="cpu", weights_only=False)["state_dict"])
phase_head.eval()
for p in phase_head.parameters():
    p.requires_grad_(False)


# --- Stage 1: Feature + Counterfactual Magnitude Target Precomputation ---
t0 = time.time()
parity_max_diff = None

@torch.no_grad()
def precompute_split(rows, split_name: str):
    global parity_max_diff
    ds = PilotFull5sDataset(rows, DATA_DIR)
    dl = DataLoader(ds, batch_size={int(args.extract_batch_size)}, shuffle=False, num_workers=2, pin_memory=True)
    feats_all, u_all, w_all, srel_all = [], [], [], []
    prev_list, flat2_list, sid_list, src_list, deg_list = [], [], [], [], []
    for b_idx, (x_np_t, s_np_t, c_np_t, flat2_b, sids, srcs, degs) in enumerate(dl):
        x_t = x_np_t.to(device, non_blocking=True)
        s_t = s_np_t.to(device, non_blocking=True)
        c_t = c_np_t.to(device, non_blocking=True)
        rms_x_raw = torch.sqrt(torch.mean(x_t.float() ** 2, dim=(-2, -1)) + 1e-8)

        comps = extract_7c_raw_batch(model, x_t, s_t)
        if parity_max_diff is None:
            dummy_u = comps["g_ph_raw"][:1, :1]
            y_def, _, _ = synthesize_a2_arm(
                model,
                {{k: (v[:1] if isinstance(v, torch.Tensor) and v.ndim >= 1 and v.shape[0] == x_t.shape[0] else v) for k, v in comps.items()}},
                "v4_7c_default",
                dummy_u,
                dummy_u,
                dummy_u,
            )
            y_ref, _ = model.forward_track(x_t[:1], s_t[:1], chunk_sec=float(cfg7c.get("chunk_sec", 8.0)), overlap_ratio=0.5)
            parity_max_diff = float(torch.max(torch.abs(y_def - y_ref)).item())
            print(f"Parity check max_abs_diff = {{parity_max_diff:.3e}}", flush=True)
            if parity_max_diff >= 1e-4:
                raise RuntimeError(f"Parity check failed: {{parity_max_diff}}")

        c_in = c_t / comps["scale"]
        z_c = stft_ms(lr_to_ms(c_in), n_fft=model.n_fft, hop=model.hop)
        mag_c = torch.sqrt(z_c.real**2 + z_c.imag**2 + 1e-12)
        targs_mag = compute_mag_targets(comps["mag_p"], comps["mag_s"], mag_c, n_win=10)
        feats = extract_blind_window_features(
            comps["x_in"], comps["s_in"], comps["z_x"], comps["z_s"], comps["h"], rms_x_raw=rms_x_raw
        )

        feats_all.append(feats.cpu())
        u_all.append(targs_mag["u_star"].cpu())
        w_all.append(targs_mag["weights"].cpu())
        srel_all.append(targs_mag["s_rel"].cpu())
        prev_list.extend(comps["p_rev"].cpu().tolist())
        flat2_list.extend([float(v) for v in flat2_b])
        sid_list.extend(list(sids))
        src_list.extend(list(srcs))
        deg_list.extend(list(degs))
        if (b_idx + 1) % 50 == 0 or (b_idx + 1) == len(dl):
            print(f"  Precompute {{split_name}}: {{len(sid_list)}}/{{len(rows)}} in {{time.time() - t0:.1f}}s", flush=True)

    return {{
        "feats": torch.cat(feats_all, dim=0),
        "u_star": torch.cat(u_all, dim=0),
        "weights": torch.cat(w_all, dim=0),
        "s_rel": torch.cat(srel_all, dim=0),
        "p_rev": np.array(prev_list, dtype=np.float64),
        "flat2": np.array(flat2_list, dtype=np.float64),
        "sids": sid_list,
        "srcs": src_list,
        "degs": deg_list,
    }}


tr_cache = precompute_split(train_rows, "train")
va_cache = precompute_split(val_rows, "val")
print(f"Stage 1 finished in {{time.time() - t0:.1f}}s", flush=True)

# Diagnostic Stage 1 AUROC of s_rel_mag on Pilot Val
is_rev = np.array([bool(set(d.split("|")) & REVERB_TAGS) for d in va_cache["degs"]], dtype=bool)
has_clip = np.array(["clip" in d.split("|") for d in va_cache["degs"]], dtype=bool)
has_bright = np.array(["bright" in d.split("|") for d in va_cache["degs"]], dtype=bool)
p_rev_v = va_cache["p_rev"]
flat2_v = va_cache["flat2"]
masks_v = {{
    "all": np.ones(len(val_rows), dtype=bool),
    "reverb_all": is_rev,
    "reverb_det": is_rev & (p_rev_v >= 0.5),
    "reverb_miss": is_rev & (p_rev_v < 0.5),
    "nonreverb_linear": (~is_rev) & (~has_clip),
    "nonreverb_clip_all": (~is_rev) & has_clip,
    "nonreverb_clip_light": (~is_rev) & has_clip & (flat2_v < 0.05),
    "nonreverb_clip_severe": (~is_rev) & has_clip & (flat2_v >= 0.05),
}}
nr_lin = masks_v["nonreverb_linear"]
nr_lin_no_br = nr_lin & (~has_bright)
srel_clip_mean = va_cache["s_rel"].numpy().mean(axis=(1, 2))
srel_hi_mean = va_cache["s_rel"].numpy()[:, :, 2:].mean(axis=(1, 2))

rev_nr = masks_v["reverb_all"] | nr_lin
miss_nr = masks_v["reverb_miss"] | nr_lin
sevc_nr = masks_v["nonreverb_clip_severe"] | nr_lin
br_nr = (has_bright & (~is_rev)) | nr_lin_no_br

s1_diag = {{
    "auroc_srel_rev": exact_auroc(masks_v["reverb_all"][rev_nr], srel_clip_mean[rev_nr]),
    "auroc_srel_miss": exact_auroc(masks_v["reverb_miss"][miss_nr], srel_clip_mean[miss_nr]),
    "auroc_srel_sevclip": exact_auroc(masks_v["nonreverb_clip_severe"][sevc_nr], srel_clip_mean[sevc_nr]),
    "auroc_srel_bright_hi": exact_auroc((has_bright & (~is_rev))[br_nr], srel_hi_mean[br_nr]),
    "mean_srel_by_group": {{g: float(srel_clip_mean[m].mean()) for g, m in masks_v.items() if m.any()}},
    "mean_ustar_by_group": {{g: float(va_cache["u_star"].numpy().mean(axis=(1, 2))[m].mean()) for g, m in masks_v.items() if m.any()}},
}}
print("Stage 1 s_rel_mag Pilot Val AUROCs:", json.dumps(s1_diag), flush=True)


# --- Stage 2: Train LocalMagUtilityHead vs GlobalMagHead ---
def train_head(head_cls, name: str, tv_weight: float):
    torch.manual_seed(SEED)
    head = head_cls().to(device)
    n_params = sum(p.numel() for p in head.parameters())
    opt = torch.optim.AdamW(head.parameters(), lr={float(args.lr)}, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max={int(args.epochs)})
    tr_dl = DataLoader(
        TensorDataset(tr_cache["feats"], tr_cache["u_star"], tr_cache["weights"]),
        batch_size={int(args.batch_size)},
        shuffle=True,
    )
    va_f = va_cache["feats"].to(device)
    va_u = va_cache["u_star"].to(device)
    va_w = va_cache["weights"].to(device)

    best_wbce = float("inf")
    best_ep = 0
    best_state = None
    hist = []
    for ep in range(1, {int(args.epochs)} + 1):
        head.train()
        tr_wbce_acc, tr_n = 0.0, 0
        for bf, bu, bw in tr_dl:
            bf, bu, bw = bf.to(device), bu.to(device), bw.to(device)
            opt.zero_grad(set_to_none=True)
            logits = head(bf)
            bce_raw = F.binary_cross_entropy_with_logits(logits, bu, reduction="none")
            wbce = (bw * bce_raw).sum() / torch.clamp(bw.sum(), min=1e-6)
            if tv_weight > 0.0:
                pr = torch.sigmoid(logits)
                loss = wbce + tv_weight * torch.abs(pr[:, 1:, :] - pr[:, :-1, :]).mean()
            else:
                loss = wbce
            loss.backward()
            torch.nn.utils.clip_grad_norm_(head.parameters(), 5.0)
            opt.step()
            bs_cur = bf.shape[0]
            tr_wbce_acc += float(wbce.item()) * bs_cur
            tr_n += bs_cur
        sched.step()

        head.eval()
        with torch.no_grad():
            v_log = head(va_f)
            v_wbce = float(((va_w * F.binary_cross_entropy_with_logits(v_log, va_u, reduction="none")).sum() / torch.clamp(va_w.sum(), min=1e-6)).item())
            v_wmae = float(((va_w * torch.abs(torch.sigmoid(v_log) - va_u)).sum() / torch.clamp(va_w.sum(), min=1e-6)).item())
        hist.append({{"ep": ep, "tr_wbce": tr_wbce_acc / tr_n, "val_wbce": v_wbce, "val_wmae": v_wmae}})
        if v_wbce < best_wbce:
            best_wbce = v_wbce
            best_ep = ep
            best_state = {{k: v.detach().cpu().clone() for k, v in head.state_dict().items()}}

    head.load_state_dict(best_state)
    head.eval()
    print(f"Head {{name}}: params={{n_params}} | best_ep={{best_ep}} | best_val_wbce={{best_wbce:.4f}}", flush=True)
    return head, best_state, hist, best_ep, n_params


local_mag_head, local_mag_state, local_hist, local_ep, local_params = train_head(
    LocalPhaseUtilityHead, "v4_8_a2_local_mag", float({args.lambda_tv})
)
global_mag_head, global_mag_state, global_hist, global_ep, global_params = train_head(
    GlobalClipPhaseHead, "v4_8_a2_global_mag", 0.0
)


def eval_stage2_head(head):
    head.eval()
    with torch.no_grad():
        vf = va_cache["feats"].to(device)
        vu = va_cache["u_star"].to(device)
        vw = va_cache["weights"].to(device)
        v_log = head(vf)
        v_prob = torch.sigmoid(v_log)
        v_wbce = float(((vw * F.binary_cross_entropy_with_logits(v_log, vu, reduction="none")).sum() / torch.clamp(vw.sum(), min=1e-6)).item())
        v_wmae = float(((vw * torch.abs(v_prob - vu)).sum() / torch.clamp(vw.sum(), min=1e-6)).item())

    prob_np = v_prob.cpu().numpy()
    srel_np = va_cache["s_rel"].numpy()
    w_np = va_cache["weights"].numpy()
    active_cell = w_np.reshape(-1) > 0.05
    global_spearman_cell = float(spearmanr(prob_np.reshape(-1)[active_cell], srel_np.reshape(-1)[active_cell]).statistic)

    def _within_clip_spearman(mask: np.ndarray, mode: str) -> float:
        idxs = np.where(mask)[0]
        vals = []
        for i in idxs:
            p_i = prob_np[i] if mode == "cell" else prob_np[i].mean(axis=1)
            s_i = srel_np[i] if mode == "cell" else srel_np[i].mean(axis=1)
            p_f, s_f = p_i.reshape(-1), s_i.reshape(-1)
            if np.std(p_f) < 1e-7 or np.std(s_f) < 1e-7:
                vals.append(0.0)
            else:
                r = spearmanr(p_f, s_f).statistic
                vals.append(0.0 if np.isnan(r) else float(r))
        return float(np.mean(vals)) if vals else 0.0

    p_mean = prob_np.mean(axis=(1, 2))
    p_hi = prob_np[:, :, 2:].mean(axis=(1, 2))
    return {{
        "val_wbce": v_wbce,
        "val_wmae": v_wmae,
        "global_cell_spearman_srel": global_spearman_cell,
        "within_clip_spearman_cell_rev": _within_clip_spearman(masks_v["reverb_all"], "cell"),
        "within_clip_spearman_cell_sevclip": _within_clip_spearman(masks_v["nonreverb_clip_severe"], "cell"),
        "within_clip_spearman_win_rev": _within_clip_spearman(masks_v["reverb_all"], "win"),
        "within_clip_spearman_win_sevclip": _within_clip_spearman(masks_v["nonreverb_clip_severe"], "win"),
        "auroc_rev_mean": exact_auroc(masks_v["reverb_all"][rev_nr], p_mean[rev_nr]),
        "auroc_miss_mean": exact_auroc(masks_v["reverb_miss"][miss_nr], p_mean[miss_nr]),
        "auroc_sevclip_mean": exact_auroc(masks_v["nonreverb_clip_severe"][sevc_nr], p_mean[sevc_nr]),
        "auroc_bright_hi": exact_auroc((has_bright & (~is_rev))[br_nr], p_hi[br_nr]),
        "mean_gate_by_group": {{g: float(p_mean[m].mean()) for g, m in masks_v.items() if m.any()}},
        "prob_np": prob_np,
    }}


s2_local = eval_stage2_head(local_mag_head)
s2_global = eval_stage2_head(global_mag_head)


# --- Stage 3: Full Waveform Synthesis + Guard Proxies on Pilot Val (N=560) ---
def compute_logmel(y_m: np.ndarray) -> np.ndarray:
    if HAS_LIBROSA:
        mel = librosa.feature.melspectrogram(y=y_m, sr=SR, n_fft=2048, hop_length=512, n_mels=128)
        return librosa.power_to_db(mel, ref=np.max)
    fb = torchaudio.functional.melscale_fbanks(1025, 0.0, 22050.0, 128, SR, norm="slaney", mel_scale="slaney")
    yt = torch.from_numpy(y_m).float()
    win = torch.hann_window(2048, periodic=True)
    z = torch.stft(yt, n_fft=2048, hop_length=512, win_length=2048, window=win, center=True, return_complex=True)
    mel = torch.einsum("fm,ft->mt", fb, z.real**2 + z.imag**2).clamp(min=1e-10)
    db = 10.0 * torch.log10(mel / torch.clamp(mel.max(), min=1e-10))
    return torch.clamp(db, min=float(db.max()) - 80.0).numpy()


def compute_mel_ssim(m1: np.ndarray, m2: np.ndarray) -> float:
    m1n = (m1 - m1.min()) / (m1.max() - m1.min() + 1e-8)
    m2n = (m2 - m2.min()) / (m2.max() - m2.min() + 1e-8)
    if HAS_SKIMAGE:
        return float(sk_ssim(m1n, m2n, data_range=1.0))
    c1, c2 = 0.01**2, 0.03**2
    mu1, mu2 = uniform_filter(m1n, size=7), uniform_filter(m2n, size=7)
    s1 = uniform_filter(m1n * m1n, size=7) - mu1 * mu1
    s2 = uniform_filter(m2n * m2n, size=7) - mu2 * mu2
    s12 = uniform_filter(m1n * m2n, size=7) - mu1 * mu2
    return float(np.mean((2.0 * mu1 * mu2 + c1) * (2.0 * s12 + c2) / np.maximum((mu1 * mu1 + mu2 * mu2 + c1) * (s1 + s2 + c2), 1e-12)))


def compute_kl1000(m_out: np.ndarray, m_ref: np.ndarray) -> float:
    p = np.mean(m_out, axis=1)
    q = np.mean(m_ref, axis=1)
    p = p / (np.sum(p) + 1e-10)
    q = q / (np.sum(q) + 1e-10)
    return float(1000.0 * np.sum(p * np.log((p + 1e-10) / (q + 1e-10))))


def stereo_energy_ratio_np(y_lr: np.ndarray) -> float:
    mid = 0.5 * (y_lr[0] + y_lr[1])
    side = 0.5 * (y_lr[0] - y_lr[1])
    return float(np.sqrt(np.mean(side**2)) / (np.sqrt(np.mean(mid**2)) + 1e-10))


def bright_ratio_t(y_lr_t: torch.Tensor) -> torch.Tensor:
    ym = 0.5 * (y_lr_t[:, 0] + y_lr_t[:, 1]).float()
    win = torch.hann_window(2048, periodic=True, device=y_lr_t.device)
    z = torch.stft(ym, n_fft=2048, hop_length=512, win_length=2048, window=win, center=True, return_complex=True)
    pw = z.real**2 + z.imag**2
    freqs = torch.linspace(0.0, float(SR) / 2.0, 1025, device=y_lr_t.device)
    mask = (freqs >= 6000.0) & (freqs < float(SR) / 2.0)
    return pw[:, mask, :].sum(dim=(-2, -1)) / (pw.sum(dim=(-2, -1)) + 1e-10)


modspec_fn = ModSpecLoss().to(device)
val_ds = PilotFull5sDataset(val_rows, DATA_DIR)
val_dl = DataLoader(val_ds, batch_size={int(args.extract_batch_size)}, shuffle=False, num_workers=2)

u_mag_local_all = torch.from_numpy(s2_local["prob_np"])
u_mag_oracle_all = va_cache["u_star"]

with torch.no_grad():
    u_ph_all = torch.sigmoid(phase_head(va_cache["feats"].to(device))).cpu()

arm_records = {{a: [] for a in ARMS}}
stereo_guard = {{a: [] for a in ("inp", "s") + ARMS}}
bright_guard = {{a: [] for a in ("inp", "s") + ARMS}}
nan_count = 0
t_s3 = time.time()
offset = 0

with torch.no_grad():
    for x_np_t, s_np_t, c_np_t, _, _, _, degs_b in val_dl:
        bsz = x_np_t.shape[0]
        x_t = x_np_t.to(device)
        s_t = s_np_t.to(device)
        c_t = c_np_t.to(device)
        comps = extract_7c_raw_batch(model, x_t, s_t)
        nf = int(comps["n_frames"].item())

        u_ph_stft = upsample_gate_to_stft(u_ph_all[offset : offset + bsz].to(device), nf, BAND_MAP_4)
        u_mag_stft = upsample_gate_to_stft(u_mag_local_all[offset : offset + bsz].to(device), nf, BAND_MAP_4)
        u_ora_stft = upsample_gate_to_stft(u_mag_oracle_all[offset : offset + bsz].to(device), nf, BAND_MAP_4)

        c_np_arr = c_np_t.numpy()
        x_np_arr = x_np_t.numpy()
        s_np_arr = s_np_t.numpy()
        mc_list = [compute_logmel(c_np_arr[i].mean(axis=0)) for i in range(bsz)]

        br_c = bright_ratio_t(c_t).cpu().numpy()
        br_x = bright_ratio_t(x_t).cpu().numpy()
        br_s = bright_ratio_t(s_t).cpu().numpy()

        for i in range(bsz):
            dset = set(degs_b[i].split("|"))
            if "stereo" in dset:
                sc_val = stereo_energy_ratio_np(c_np_arr[i])
                stereo_guard["inp"].append(abs(sc_val - stereo_energy_ratio_np(x_np_arr[i])))
                stereo_guard["s"].append(abs(sc_val - stereo_energy_ratio_np(s_np_arr[i])))
            if "bright" in dset:
                bright_guard["inp"].append(abs(float(br_c[i] - br_x[i])))
                bright_guard["s"].append(abs(float(br_c[i] - br_s[i])))

        for aname in ARMS:
            y_arm, g_ph_b, g_mag_b = synthesize_a2_arm(model, comps, aname, u_ph_stft, u_mag_stft, u_ora_stft)
            hm_t = compute_high_mod_targets(y_arm, y_arm, c_t)["d_p"].mean(dim=(1, 2))
            br_y = bright_ratio_t(y_arm).cpu().numpy()
            y_np_arr = y_arm.cpu().numpy()
            g_ph_np = g_ph_b.cpu().numpy()
            g_mag_np = g_mag_b.cpu().numpy()
            for i in range(bsz):
                dset = set(degs_b[i].split("|"))
                if "stereo" in dset:
                    sc_val = stereo_energy_ratio_np(c_np_arr[i])
                    stereo_guard[aname].append(abs(sc_val - stereo_energy_ratio_np(y_np_arr[i])))
                if "bright" in dset:
                    bright_guard[aname].append(abs(float(br_c[i] - br_y[i])))

                ms_val = float(modspec_fn(y_arm[i : i + 1], c_t[i : i + 1]).item())
                m_out = compute_logmel(y_np_arr[i].mean(axis=0))
                ssim_val = compute_mel_ssim(m_out, mc_list[i])
                kl_val = compute_kl1000(m_out, mc_list[i])
                hm_val = float(hm_t[i].item())
                for v in (hm_val, ms_val, ssim_val, kl_val):
                    if not np.isfinite(v):
                        nan_count += 1
                arm_records[aname].append({{
                    "mel_ssim": ssim_val,
                    "kl1000": kl_val,
                    "high_mod": hm_val,
                    "mod_spec": ms_val,
                    "g_ph_mean": float(g_ph_np[i]),
                    "g_mag_mean": float(g_mag_np[i]),
                }})
        offset += bsz

print(f"Stage 3 synthesis finished in {{time.time() - t_s3:.1f}}s", flush=True)

stage3_summary = {{}}
for gname, gm in masks_v.items():
    if not gm.any():
        continue
    idxs = np.where(gm)[0]
    stage3_summary[gname] = {{"n": int(gm.sum())}}
    for aname in ARMS:
        recs = [arm_records[aname][i] for i in idxs]
        stage3_summary[gname][aname] = {{
            k: float(np.mean([r[k] for r in recs]))
            for k in ("mel_ssim", "kl1000", "high_mod", "mod_spec", "g_ph_mean", "g_mag_mean")
        }}


def summarize_guard(gdict):
    inp_e = float(np.mean(gdict["inp"]))
    s_e = float(np.mean(gdict["s"]))
    out = {{"n": len(gdict["inp"]), "input_err": inp_e, "a0_err": s_e, "arms": {{}}}}
    for aname in ARMS:
        ae = float(np.mean(gdict[aname]))
        norm = (ae - s_e) / inp_e if inp_e > 1e-12 else 0.0
        out["arms"][aname] = {{"err": ae, "norm": norm}}
    return out


guards_pilot = {{"stereo": summarize_guard(stereo_guard), "bright": summarize_guard(bright_guard)}}

out_dir = Path("/kaggle/working/out/v4_8_a2")
out_dir.mkdir(parents=True, exist_ok=True)
torch.save({{"state_dict": local_mag_state, "epoch": local_ep, "params": local_params}}, out_dir / "local_mag_head.pt")
torch.save({{"state_dict": global_mag_state, "epoch": global_ep, "params": global_params}}, out_dir / "global_mag_head.pt")

summary = {{
    "seed": SEED,
    "n_train": len(train_rows),
    "n_val": len(val_rows),
    "parity_max_abs_diff": parity_max_diff,
    "nan_count": nan_count,
    "has_librosa": HAS_LIBROSA,
    "has_skimage": HAS_SKIMAGE,
    "elapsed_total_sec": round(time.time() - t0, 1),
    "group_counts": {{g: int(m.sum()) for g, m in masks_v.items()}},
    "stage1_srel_mag": s1_diag,
    "stage2_prediction": {{
        "v4_8_a2_local_mag": {{k: v for k, v in s2_local.items() if k != "prob_np"}} | {{"best_ep": local_ep, "params": local_params}},
        "v4_8_a2_global_mag": {{k: v for k, v in s2_global.items() if k != "prob_np"}} | {{"best_ep": global_ep, "params": global_params}},
    }},
    "stage3_synthesis": stage3_summary,
    "guards_pilot": guards_pilot,
    "train_history": {{"local_mag": local_hist, "global_mag": global_hist}},
}}
(out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

fieldnames = ["sample_id", "source_id", "degs", "p_rev", "flat2", "u_star_mag_mean", "u_mag_local_mean", "u_ph_local_mean"]
for aname in ARMS:
    for mk in ("mel_ssim", "kl1000", "high_mod", "mod_spec"):
        fieldnames.append(f"{{aname}}_{{mk}}")
with (out_dir / "val_per_clip.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=fieldnames)
    w.writeheader()
    ustar_m = u_mag_oracle_all.numpy().mean(axis=(1, 2))
    uph_m = u_ph_all.numpy().mean(axis=(1, 2))
    for i in range(len(val_rows)):
        row = {{
            "sample_id": va_cache["sids"][i],
            "source_id": va_cache["srcs"][i],
            "degs": va_cache["degs"][i],
            "p_rev": float(p_rev_v[i]),
            "flat2": float(flat2_v[i]),
            "u_star_mag_mean": float(ustar_m[i]),
            "u_mag_local_mean": float(s2_local["prob_np"][i].mean()),
            "u_ph_local_mean": float(uph_m[i]),
        }}
        for aname in ARMS:
            for mk in ("mel_ssim", "kl1000", "high_mod", "mod_spec"):
                row[f"{{aname}}_{{mk}}"] = arm_records[aname][i][mk]
        w.writerow(row)

print("V4_8_A2_DONE", flush=True)
'''

    full_script = header + models_src + "\n" + losses_src + "\n" + phase_src + "\n" + driver
    script_path = k_dir / "train_a2.py"
    script_path.write_text(full_script, encoding="utf-8")
    py_compile.compile(str(script_path), doraise=True)

    meta = {
        "id": f"{owner}/{args.k_slug}",
        "title": args.k_slug,
        "code_file": "train_a2.py",
        "language": "python",
        "kernel_type": "script",
        "is_private": True,
        "enable_gpu": True,
        "enable_tpu": False,
        "enable_internet": False,
        "dataset_sources": [ds_ref],
        "competition_sources": [],
        "kernel_sources": [args.ckpt_kernel_slug, args.phase_kernel_slug],
        "model_sources": [],
    }
    (k_dir / "kernel-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    if args.dry_run:
        print(f"DRY_RUN verified py_compile cleanly: {script_path}", flush=True)
        return

    for attempt in range(5):
        try:
            api.kernels_push(str(k_dir))
            break
        except Exception as e:
            print(f"kernels_push retry {attempt + 1}: {e}", flush=True)
            time.sleep(15)
    print(f"Pushed {owner}/{args.k_slug}!", flush=True)


if __name__ == "__main__":
    main()
