"""Push Kaggle GPU kernel for V4-8 Step 2: Train & Evaluate LocalPhaseUtilityHead vs GlobalClipPhaseHead.

Precomputes frozen V4-7c backbone features + counterfactual high_mod phase-utility targets on Pilot Train (2,800)
and Pilot Val (560) using full 5.0s clips, trains both heads under identical weighted BCE supervision on Pilot Train,
and compares actual waveform synthesis (V4-7c default vs Global Gate vs Local Head vs Oracle) on unseen Pilot Val.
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
    ap.add_argument("--account-line", type=int, default=2, help="2 = lquangnhtt (owns sonicmaster-v4-pilot-v4-7c-run)")
    ap.add_argument("--ds-slug", default="aajayagh/sonicmaster-v4-pilot-5s")
    ap.add_argument("--init-kernel-slug", default="lquangnhtt/sonicmaster-v4-pilot-v4-7c-run")
    ap.add_argument("--init-ds-slug", default="")
    ap.add_argument("--init-ckpt-glob", default="*best.pt")
    ap.add_argument("--k-slug", default="sonicmaster-v4-8-step2-pilot")
    ap.add_argument("--epochs", type=int, default=35)
    ap.add_argument("--batch-size", type=int, default=64)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--lambda-tv", type=float, default=0.05)
    ap.add_argument("--extract-batch-size", type=int, default=8)
    ap.add_argument("--seed", type=int, default=20261129)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    k_dir = ROOT / "artifacts" / "10_extension" / "v4" / "kaggle_kernel_v4_8_step2"
    k_dir.mkdir(parents=True, exist_ok=True)

    if args.dry_run:
        owner = "dryrun"
    else:
        api, owner = get_api(args.account_line)
    ds_ref = args.ds_slug if "/" in args.ds_slug else f"{owner}/{args.ds_slug}"
    init_k_slug = args.init_kernel_slug.strip()
    init_ds_slug = args.init_ds_slug.strip()
    if init_ds_slug and "/" not in init_ds_slug:
        init_ds_slug = f"{owner}/{init_ds_slug}"
    init_leaf = (init_ds_slug or init_k_slug).split("/")[-1]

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

INIT_CKPT_GLOB = {repr(args.init_ckpt_glob)}
INIT_LEAF = {repr(init_leaf)}
matches = sorted(DATA_WAIT_ROOT.rglob(INIT_CKPT_GLOB))
if not matches:
    for _ in range(30):
        matches = sorted(DATA_WAIT_ROOT.rglob(INIT_CKPT_GLOB))
        if matches:
            break
        time.sleep(2)
if not matches:
    raise RuntimeError(f"Init checkpoint {{INIT_CKPT_GLOB!r}} not found under /kaggle/input")
preferred = [m for m in matches if INIT_LEAF and INIT_LEAF in str(m)]
CKPT_PATH = preferred[0] if preferred else matches[0]
print(f"Using frozen V4-7c ckpt: {{CKPT_PATH}}", flush=True)

meta = json.loads((DATA_DIR / "pilot_meta.json").read_text())
train_rows = meta["train_rows"]
val_rows = meta["val_rows"]
print(f"Pilot split sizes: train={{len(train_rows)}}, val={{len(val_rows)}}", flush=True)

N_CLIP_SAMPLES = 220500  # 5.0s -> W=10 exact 0.5s windows
REVERB_TAGS = {{"small", "big", "mix", "real"}}
BAND_MAP_4 = build_band_map_4(n_freqs=1025, sr=SR)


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
def extract_7c_components_batch(model: HybridV4Net, x_t: torch.Tensor, s_t: torch.Tensor) -> dict[str, torch.Tensor]:
    """Batched extraction of frozen V4-7c components matching forward_track."""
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
        if dec.use_additive_residual:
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
    g_ph = g_ph_band[:, :, dec.band_map, :]

    cues = dec.mod_cue_extractor(z_x_c, z_s_c)
    p_rev = torch.sigmoid(dec.reverb_head(h, cues))
    p_rev_4d = p_rev[:, None, None, None]
    g_ph_eff = 1.0 - (1.0 - g_ph) * (1.0 - p_rev_4d)
    gamma_bins = (0.90 * torch.sigmoid(dec.gamma_band_logits))[dec.band_map]
    g_m_eff = g_ms + p_rev_4d * gamma_bins[None, None, :, None] * (1.0 - g_ms)

    ex_pow_m = z_x_c[:, 0].real**2 + z_x_c[:, 0].imag**2
    es_pow_m = z_s_c[:, 0].real**2 + z_s_c[:, 0].imag**2
    ex_hf_r = ex_pow_m[:, dec.hf_band_mask, :].sum(dim=(-2, -1)) / (ex_pow_m.sum(dim=(-2, -1)) + 1e-8)
    es_hf_r = es_pow_m[:, dec.hf_band_mask, :].sum(dim=(-2, -1)) / (es_pow_m.sum(dim=(-2, -1)) + 1e-8)
    lhr_hf = torch.log((es_hf_r + 1e-5) / (ex_hf_r + 1e-5))
    p_hf_def = torch.sigmoid(dec.hf_def_slope * (lhr_hf - dec.hf_def_tau))[:, None, None, None]
    alpha_hf = torch.sigmoid(dec.hf_def_alpha_logit)
    w_hf = alpha_hf * p_hf_def * dec.hf_band_mask[None, None, :, None].to(dtype=g_m_eff.dtype)
    g_m_eff = g_m_eff + w_hf * (1.0 - g_m_eff)

    mag_fused = (1.0 - g_m_eff) * mag_p + g_m_eff * mag_s
    r_ms = torch.stack([torch.cat(r_m_list, dim=1), torch.cat(r_s_list, dim=1)], dim=1)
    r_gate = (1.0 - p_rev_4d) * (1.0 - w_hf)
    r_term = dec.residual_scale * r_gate * r_ms

    return {{
        "x_in": x_in,
        "s_in": s_in,
        "z_x": z_x_c,
        "z_s": z_s_c,
        "h": h,
        "mag_fused": mag_fused,
        "u_p": u_p,
        "u_s": u_s,
        "g_ph_eff": g_ph_eff,
        "r_term": r_term,
        "p_rev": p_rev,
        "scale": scale,
        "n_samples": torch.tensor(n_samples, device=x_t.device),
        "n_frames": torch.tensor(n_frames, device=x_t.device),
    }}


@torch.no_grad()
def synthesize_batch(model: HybridV4Net, comps: dict[str, torch.Tensor], g_ph_tensor: torch.Tensor | float) -> torch.Tensor:
    u_mix = (1.0 - g_ph_tensor) * comps["u_p"] + g_ph_tensor * comps["u_s"]
    u_norm = torch.sqrt(u_mix.real**2 + u_mix.imag**2 + 1e-6)
    u_out = u_mix / u_norm
    z_hat = comps["mag_fused"] * u_out + comps["r_term"]
    y_ms = istft_ms(z_hat, length=int(comps["n_samples"].item()), n_fft=model.n_fft, hop=model.hop)
    return ms_to_lr(y_ms) * comps["scale"]


device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
ckpt = torch.load(CKPT_PATH, map_location="cpu", weights_only=False)
cfg = ckpt.get("inference_config", {{}})
model = HybridV4Net(
    "v4_7c",
    hop=int(cfg.get("hop", 512)),
    gate_bias_init=float(cfg.get("gate_bias_init", -1.5)),
).to(device)
model.load_state_dict(ckpt["model"])
model.eval()
for p in model.parameters():
    p.requires_grad_(False)


# --- Stage 1: Feature + Counterfactual Target Precomputation ---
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

        comps = extract_7c_components_batch(model, x_t, s_t)
        y_def = synthesize_batch(model, comps, comps["g_ph_eff"])
        if parity_max_diff is None:
            y_ref, _ = model.forward_track(x_t[:1], s_t[:1], chunk_sec=float(cfg.get("chunk_sec", 8.0)), overlap_ratio=0.5)
            parity_max_diff = float(torch.max(torch.abs(y_def[:1] - y_ref)).item())
            print(f"Parity check max_abs_diff = {{parity_max_diff:.3e}}", flush=True)
            if parity_max_diff >= 1e-4:
                raise RuntimeError(f"Parity check failed: {{parity_max_diff}}")

        y_p = synthesize_batch(model, comps, 0.0)
        y_s = synthesize_batch(model, comps, 1.0)
        targs = compute_high_mod_targets(y_p, y_s, c_t)
        feats = extract_blind_window_features(
            comps["x_in"], comps["s_in"], comps["z_x"], comps["z_s"], comps["h"], rms_x_raw=rms_x_raw
        )

        feats_all.append(feats.cpu())
        u_all.append(targs["u_star"].cpu())
        w_all.append(targs["weights"].cpu())
        srel_all.append(targs["s_rel"].cpu())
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


# --- Stage 2: Train LocalPhaseUtilityHead vs GlobalClipPhaseHead ---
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
        tr_loss_acc, tr_wbce_acc, tr_n = 0.0, 0.0, 0
        for bf, bu, bw in tr_dl:
            bf, bu, bw = bf.to(device), bu.to(device), bw.to(device)
            opt.zero_grad(set_to_none=True)
            logits = head(bf)
            bce_raw = F.binary_cross_entropy_with_logits(logits, bu, reduction="none")
            wbce = (bw * bce_raw).sum() / torch.clamp(bw.sum(), min=1e-6)
            if tv_weight > 0.0:
                pr = torch.sigmoid(logits)
                ltv = torch.abs(pr[:, 1:, :] - pr[:, :-1, :]).mean()
                loss = wbce + tv_weight * ltv
            else:
                loss = wbce
            loss.backward()
            torch.nn.utils.clip_grad_norm_(head.parameters(), 5.0)
            opt.step()
            bs_cur = bf.shape[0]
            tr_loss_acc += float(loss.item()) * bs_cur
            tr_wbce_acc += float(wbce.item()) * bs_cur
            tr_n += bs_cur
        sched.step()

        head.eval()
        with torch.no_grad():
            v_log = head(va_f)
            v_bce_raw = F.binary_cross_entropy_with_logits(v_log, va_u, reduction="none")
            v_wbce = float(((va_w * v_bce_raw).sum() / torch.clamp(va_w.sum(), min=1e-6)).item())
            v_prob = torch.sigmoid(v_log)
            v_wmae = float(((va_w * torch.abs(v_prob - va_u)).sum() / torch.clamp(va_w.sum(), min=1e-6)).item())
        hist.append({{"ep": ep, "tr_wbce": tr_wbce_acc / tr_n, "val_wbce": v_wbce, "val_wmae": v_wmae}})
        if v_wbce < best_wbce:
            best_wbce = v_wbce
            best_ep = ep
            best_state = {{k: v.detach().cpu().clone() for k, v in head.state_dict().items()}}

    head.load_state_dict(best_state)
    head.eval()
    print(f"Head {{name}}: params={{n_params}} | best_ep={{best_ep}} | best_val_wbce={{best_wbce:.4f}}", flush=True)
    return head, best_state, hist, best_ep, n_params


local_head, local_state, local_hist, local_ep, local_params = train_head(
    LocalPhaseUtilityHead, "v4_8_local", float({args.lambda_tv})
)
global_head, global_state, global_hist, global_ep, global_params = train_head(
    GlobalClipPhaseHead, "v4_8_global", 0.0
)

# Group masks on Pilot Val
is_rev = np.array([bool(set(d.split("|")) & REVERB_TAGS) for d in va_cache["degs"]], dtype=bool)
has_clip = np.array(["clip" in d.split("|") for d in va_cache["degs"]], dtype=bool)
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


def eval_stage2_head(head, name: str):
    head.eval()
    with torch.no_grad():
        vf = va_cache["feats"].to(device)
        vu = va_cache["u_star"].to(device)
        vw = va_cache["weights"].to(device)
        v_log = head(vf)
        v_prob = torch.sigmoid(v_log)
        v_wbce = float(((vw * F.binary_cross_entropy_with_logits(v_log, vu, reduction="none")).sum() / torch.clamp(vw.sum(), min=1e-6)).item())
        v_wmae = float(((vw * torch.abs(v_prob - vu)).sum() / torch.clamp(vw.sum(), min=1e-6)).item())

    prob_np = v_prob.cpu().numpy()  # (560, 10, 4)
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
            p_f = p_i.reshape(-1)
            s_f = s_i.reshape(-1)
            if np.std(p_f) < 1e-7 or np.std(s_f) < 1e-7:
                vals.append(0.0)
            else:
                r = spearmanr(p_f, s_f).statistic
                vals.append(0.0 if np.isnan(r) else float(r))
        return float(np.mean(vals)) if vals else 0.0

    p_mean = prob_np.mean(axis=(1, 2))
    p_max = prob_np.max(axis=(1, 2))
    rev_nr = masks_v["reverb_all"] | masks_v["nonreverb_linear"]
    miss_nr = masks_v["reverb_miss"] | masks_v["nonreverb_linear"]
    sevc_nr = masks_v["nonreverb_clip_severe"] | masks_v["nonreverb_linear"]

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
        "auroc_sevclip_max": exact_auroc(masks_v["nonreverb_clip_severe"][sevc_nr], p_max[sevc_nr]),
        "mean_gate_by_group": {{g: float(p_mean[m].mean()) for g, m in masks_v.items() if m.any()}},
        "prob_np": prob_np,
    }}


s2_local = eval_stage2_head(local_head, "v4_8_local")
s2_global = eval_stage2_head(global_head, "v4_8_global")


# --- Stage 3: Actual Waveform Synthesis Comparison on Pilot Val (N=560) ---
def _fallback_logmel_np(y_m: np.ndarray) -> np.ndarray:
    fb = torchaudio.functional.melscale_fbanks(1025, 0.0, 22050.0, 128, SR, norm="slaney", mel_scale="slaney")
    yt = torch.from_numpy(y_m).float()
    win = torch.hann_window(2048, periodic=True)
    z = torch.stft(yt, n_fft=2048, hop_length=512, win_length=2048, window=win, center=True, return_complex=True)
    mel = torch.einsum("fm,ft->mt", fb, z.real**2 + z.imag**2).clamp(min=1e-10)
    db = 10.0 * torch.log10(mel / torch.clamp(mel.max(), min=1e-10))
    return torch.clamp(db, min=float(db.max()) - 80.0).numpy()


def compute_logmel(y_m: np.ndarray) -> np.ndarray:
    if HAS_LIBROSA:
        mel = librosa.feature.melspectrogram(y=y_m, sr=SR, n_fft=2048, hop_length=512, n_mels=128)
        return librosa.power_to_db(mel, ref=np.max)
    return _fallback_logmel_np(y_m)


def compute_mel_ssim(m1: np.ndarray, m2: np.ndarray) -> float:
    m1n = (m1 - m1.min()) / (m1.max() - m1.min() + 1e-8)
    m2n = (m2 - m2.min()) / (m2.max() - m2.min() + 1e-8)
    if HAS_SKIMAGE:
        return float(sk_ssim(m1n, m2n, data_range=1.0))
    # Pure scipy fallback matching Wang et al. 7x7 window SSIM
    c1, c2 = 0.01**2, 0.03**2
    mu1 = uniform_filter(m1n, size=7)
    mu2 = uniform_filter(m2n, size=7)
    s1 = uniform_filter(m1n * m1n, size=7) - mu1 * mu1
    s2 = uniform_filter(m2n * m2n, size=7) - mu2 * mu2
    s12 = uniform_filter(m1n * m2n, size=7) - mu1 * mu2
    num = (2.0 * mu1 * mu2 + c1) * (2.0 * s12 + c2)
    den = (mu1 * mu1 + mu2 * mu2 + c1) * (s1 + s2 + c2)
    return float(np.mean(num / np.maximum(den, 1e-12)))


def compute_kl1000(m_out: np.ndarray, m_ref: np.ndarray) -> float:
    p = np.mean(m_out, axis=1)
    q = np.mean(m_ref, axis=1)
    p = p / (np.sum(p) + 1e-10)
    q = q / (np.sum(q) + 1e-10)
    return float(1000.0 * np.sum(p * np.log((p + 1e-10) / (q + 1e-10))))


modspec_fn = ModSpecLoss().to(device)
arms = ("v4_7c_default", "v4_8_global", "v4_8_local", "v4_8_oracle_local")
val_ds = PilotFull5sDataset(val_rows, DATA_DIR)
val_dl = DataLoader(val_ds, batch_size={int(args.extract_batch_size)}, shuffle=False, num_workers=2)

u_global_all = torch.from_numpy(s2_global["prob_np"])
u_local_all = torch.from_numpy(s2_local["prob_np"])
u_oracle_all = va_cache["u_star"]

arm_records = {{a: [] for a in arms}}
nan_count = 0
t_s3 = time.time()
offset = 0

with torch.no_grad():
    for x_np_t, s_np_t, c_np_t, _, _, _, _ in val_dl:
        bsz = x_np_t.shape[0]
        x_t = x_np_t.to(device)
        s_t = s_np_t.to(device)
        c_t = c_np_t.to(device)
        comps = extract_7c_components_batch(model, x_t, s_t)
        nf = int(comps["n_frames"].item())

        c_np_arr = c_np_t.numpy()
        mc_list = [compute_logmel(c_np_arr[i].mean(axis=0)) for i in range(bsz)]

        gates = {{
            "v4_7c_default": comps["g_ph_eff"],
            "v4_8_global": upsample_gate_to_stft(u_global_all[offset : offset + bsz].to(device), nf, BAND_MAP_4),
            "v4_8_local": upsample_gate_to_stft(u_local_all[offset : offset + bsz].to(device), nf, BAND_MAP_4),
            "v4_8_oracle_local": upsample_gate_to_stft(u_oracle_all[offset : offset + bsz].to(device), nf, BAND_MAP_4),
        }}

        for aname in arms:
            y_arm = synthesize_batch(model, comps, gates[aname])
            hm_t = compute_high_mod_targets(y_arm, y_arm, c_t)["d_p"].mean(dim=(1, 2))  # (B,)
            y_np_arr = y_arm.cpu().numpy()
            g_mean_b = gates[aname].mean(dim=(-3, -2, -1)).cpu().numpy()
            for i in range(bsz):
                yi = y_arm[i : i + 1]
                ci = c_t[i : i + 1]
                ms_val = float(modspec_fn(yi, ci).item())
                m_out = compute_logmel(y_np_arr[i].mean(axis=0))
                ssim_val = compute_mel_ssim(m_out, mc_list[i])
                kl_val = compute_kl1000(m_out, mc_list[i])
                hm_val = float(hm_t[i].item())
                for v in (hm_val, ms_val, ssim_val, kl_val):
                    if not np.isfinite(v):
                        nan_count += 1
                arm_records[aname].append({{
                    "high_mod": hm_val,
                    "mod_spec": ms_val,
                    "mel_ssim": ssim_val,
                    "kl1000": kl_val,
                    "g_ph_mean": float(g_mean_b[i]),
                }})
        offset += bsz

print(f"Stage 3 synthesis finished in {{time.time() - t_s3:.1f}}s | LIBROSA={{HAS_LIBROSA}} SKIMAGE={{HAS_SKIMAGE}}", flush=True)

stage3_summary = {{}}
for gname, gm in masks_v.items():
    if not gm.any():
        continue
    idxs = np.where(gm)[0]
    stage3_summary[gname] = {{"n": int(gm.sum())}}
    for aname in arms:
        recs = [arm_records[aname][i] for i in idxs]
        stage3_summary[gname][aname] = {{
            k: float(np.mean([r[k] for r in recs]))
            for k in ("high_mod", "kl1000", "mel_ssim", "mod_spec", "g_ph_mean")
        }}

out_dir = Path("/kaggle/working/out/v4_8_step2")
out_dir.mkdir(parents=True, exist_ok=True)
torch.save({{"state_dict": local_state, "epoch": local_ep, "params": local_params}}, out_dir / "local_head.pt")
torch.save({{"state_dict": global_state, "epoch": global_ep, "params": global_params}}, out_dir / "global_head.pt")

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
    "stage2_prediction": {{
        "v4_8_local": {{k: v for k, v in s2_local.items() if k != "prob_np"}} | {{"best_ep": local_ep, "params": local_params}},
        "v4_8_global": {{k: v for k, v in s2_global.items() if k != "prob_np"}} | {{"best_ep": global_ep, "params": global_params}},
    }},
    "stage3_synthesis": stage3_summary,
    "train_history": {{"local": local_hist, "global": global_hist}},
}}
(out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

# Save per-clip CSV for Pilot Val
fieldnames = ["sample_id", "source_id", "degs", "p_rev", "flat2", "u_star_mean", "u_global_mean", "u_local_mean"]
for aname in arms:
    for mk in ("high_mod", "kl1000", "mel_ssim", "mod_spec", "g_ph_mean"):
        fieldnames.append(f"{{aname}}_{{mk}}")
with (out_dir / "val_per_clip.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=fieldnames)
    w.writeheader()
    u_star_m = u_oracle_all.numpy().mean(axis=(1, 2))
    for i in range(len(val_rows)):
        row = {{
            "sample_id": va_cache["sids"][i],
            "source_id": va_cache["srcs"][i],
            "degs": va_cache["degs"][i],
            "p_rev": float(p_rev_v[i]),
            "flat2": float(flat2_v[i]),
            "u_star_mean": float(u_star_m[i]),
            "u_global_mean": float(s2_global["prob_np"][i].mean()),
            "u_local_mean": float(s2_local["prob_np"][i].mean()),
        }}
        for aname in arms:
            for mk in ("high_mod", "kl1000", "mel_ssim", "mod_spec", "g_ph_mean"):
                row[f"{{aname}}_{{mk}}"] = arm_records[aname][i][mk]
        w.writerow(row)

print("V4_8_STEP2_DONE", flush=True)
'''

    full_script = header + models_src + "\n" + losses_src + "\n" + phase_src + "\n" + driver
    script_path = k_dir / "train_step2.py"
    script_path.write_text(full_script, encoding="utf-8")
    py_compile.compile(str(script_path), doraise=True)

    meta = {
        "id": f"{owner}/{args.k_slug}",
        "title": args.k_slug,
        "code_file": "train_step2.py",
        "language": "python",
        "kernel_type": "script",
        "is_private": True,
        "enable_gpu": True,
        "enable_tpu": False,
        "enable_internet": False,
        "dataset_sources": [ds_ref] + ([init_ds_slug] if init_ds_slug else []),
        "competition_sources": [],
        "kernel_sources": [init_k_slug] if (init_k_slug and not init_ds_slug) else [],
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
