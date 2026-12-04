"""Push Kaggle GPU kernel for Option 2 Stage 1 (V5-Iter1-U): Iterative Rendered-Action Counterfactual Utility Learning.

100% degradation-label-free & PQ-free: renders complete V5-BlindRoute-v3 actions (A1_keepP, A3_routeS, A4_fullS)
on Pilot Train (2,800) and Pilot Val (560), scores modulation + macro-band energy-ratio distortion against clean c,
and trains V5IterUtilityNet (routing utility u_act + input-conditioned magnitude ceiling delta g_act) on 28-dim blind cues.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import py_compile
import time
from pathlib import Path

from kaggle.api.kaggle_api_extended import KaggleApi

ROOT = Path(__file__).resolve().parents[2]
REVERB_MISS_VAL_IDS = (
    "1150733_deg7", "1191136_deg5", "1194093_deg7", "1287790_deg7",
    "1341142_deg5", "1341142_deg6", "1341142_deg7", "1387523_deg5",
    "1507389_deg5", "152657_deg7", "1536427_deg7", "1698784_deg6",
    "1707452_deg5", "1860160_deg6", "1860160_deg7", "1911640_deg6",
    "1932941_deg5", "1941577_deg5", "1941577_deg7", "1997783_deg6",
    "873615_deg7", "937339_deg4", "937339_deg5",
)


def get_api(line_idx: int = 5) -> tuple[KaggleApi, str]:
    lines = [l.strip() for l in Path("C:/Users/ADMIN/.kaggle/access_token.txt").read_text().splitlines() if l.strip()]
    os.environ["KAGGLE_API_TOKEN"] = lines[line_idx]
    api = KaggleApi()
    api.authenticate()
    return api, str(api.config_values["username"])


def _strip_extension_imports(src: str) -> str:
    """Strip future annotations and all single/multi-line `from scripts.extension...` imports."""
    out: list[str] = []
    skip_paren = False
    for ln in src.splitlines():
        st = ln.strip()
        if skip_paren:
            if ")" in st:
                skip_paren = False
            continue
        if st == "from __future__ import annotations":
            continue
        if st.startswith("from scripts.extension."):
            if "(" in st and ")" not in st:
                skip_paren = True
            continue
        out.append(ln)
    return "\n".join(out) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--account-line", type=int, default=5, help="5 = nthkhanh")
    ap.add_argument("--ds-slug", default="aajayagh/sonicmaster-v4-pilot-5s")
    ap.add_argument("--ckpt-ds-slug", default="nthkhanh/sonicmaster-v5-br3-ckpt")
    ap.add_argument("--k-slug", default="sonicmaster-v5-iter1-u-pilot")
    ap.add_argument(
        "--br3-ckpt",
        type=Path,
        default=ROOT / "artifacts" / "10_extension" / "v5" / "v5_blind_route_v3" / "out" / "v5_blind_route_v3" / "best.pt",
    )
    ap.add_argument("--epochs", type=int, default=40)
    ap.add_argument("--batch-size", type=int, default=64)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--lambda-tv", type=float, default=0.05)
    ap.add_argument("--w-low", type=float, default=0.5)
    ap.add_argument("--w-eq", type=float, default=0.25)
    ap.add_argument("--b0-route", type=float, default=0.03)
    ap.add_argument("--tau-route", type=float, default=0.08)
    ap.add_argument("--tau-mag", type=float, default=0.10)
    ap.add_argument("--extract-batch-size", type=int, default=8)
    ap.add_argument("--seed", type=int, default=20261202)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if not args.br3_ckpt.is_file():
        raise FileNotFoundError(f"Missing V5-BlindRoute-v3 checkpoint: {args.br3_ckpt}")
    br3_sha256 = hashlib.sha256(args.br3_ckpt.read_bytes()).hexdigest()

    k_dir = ROOT / "artifacts" / "10_extension" / "v5" / "kaggle_kernel_v5_iter1_u"
    k_dir.mkdir(parents=True, exist_ok=True)

    if args.dry_run:
        owner = "dryrun"
    else:
        api, owner = get_api(args.account_line)
    ds_ref = args.ds_slug if "/" in args.ds_slug else f"{owner}/{args.ds_slug}"
    ckpt_ds_ref = args.ckpt_ds_slug if "/" in args.ckpt_ds_slug else f"{owner}/{args.ckpt_ds_slug}"

    models_src = _strip_extension_imports((ROOT / "scripts" / "extension" / "v4_models.py").read_text(encoding="utf-8"))
    phase_src = _strip_extension_imports((ROOT / "scripts" / "extension" / "v4_8_phase_utility.py").read_text(encoding="utf-8"))
    v5_src = _strip_extension_imports((ROOT / "scripts" / "extension" / "v5_core.py").read_text(encoding="utf-8"))

    header = (
        "from __future__ import annotations\n\n"
        "import os\n"
        'os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")\n\n'
    )

    driver = f'''
import csv, hashlib, json, random, time, zipfile
from pathlib import Path
import numpy as np
import torch
import torch.nn.functional as F
from scipy.stats import rankdata, spearmanr
from torch.utils.data import DataLoader, Dataset, TensorDataset

SEED = {int(args.seed)}
random.seed(SEED)
np.random.seed(SEED)
torch.manual_seed(SEED)
torch.cuda.manual_seed_all(SEED)

BR3_SHA256 = {br3_sha256!r}
INPUT_ROOT = Path("/kaggle/input")
DATA_DIR = None
BR3_CKPT_PATH = None
for _ in range(60):
    f_meta = list(INPUT_ROOT.rglob("pilot_meta.json"))
    f_ckpt = list(INPUT_ROOT.rglob("best.pt"))
    if f_meta and f_ckpt:
        DATA_DIR = f_meta[0].parent
        BR3_CKPT_PATH = f_ckpt[0]
        break
    time.sleep(5)
if DATA_DIR is None or BR3_CKPT_PATH is None:
    raise RuntimeError("Missing pilot_meta.json or br3 best.pt under /kaggle/input")

got_sha = hashlib.sha256(BR3_CKPT_PATH.read_bytes()).hexdigest()
if got_sha != BR3_SHA256:
    raise RuntimeError(f"BR3 checkpoint SHA-256 mismatch: {{got_sha}} != {{BR3_SHA256}}")
print(f"Verified br3 best.pt sha256={{got_sha[:16]}}...", flush=True)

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

meta = json.loads((DATA_DIR / "pilot_meta.json").read_text())
train_rows = meta["train_rows"]
val_rows = meta["val_rows"]
print(f"Pilot split sizes: train={{len(train_rows)}}, val={{len(val_rows)}}", flush=True)

N_CLIP_SAMPLES = 220500
REVERB_TAGS = {{"small", "big", "mix", "real"}}
REV_MISS_IDS = set({repr(REVERB_MISS_VAL_IDS)})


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
def render_a1_a3_from_br3(model: V5BlindRouteNet, x_in: torch.Tensor, s_in: torch.Tensor, raw_stats: torch.Tensor):
    n_samples = x_in.shape[-1]
    z_x = stft_ms(lr_to_ms(x_in), n_fft=model.n_fft, hop=model.hop)
    z_s = stft_ms(lr_to_ms(s_in), n_fft=model.n_fft, hop=model.hop)
    zc_x = compress_stft(z_x)
    zc_s = compress_stft(z_s)
    with torch.amp.autocast(device_type="cuda", enabled=True):
        h = model.encoder(zc_x, zc_s, raw_stats)
        for blk in model.blocks:
            h = blk(h)

    dec = model.decoder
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

    mag_p = torch.sqrt(f_w.real**2 + f_w.imag**2 + 1e-12)
    mag_s = torch.sqrt(z_s_c.real**2 + z_s_c.imag**2 + 1e-12)
    u_p = f_w / mag_p
    u_s = z_s_c / mag_s
    gamma_bins = (0.90 * torch.sigmoid(model.gamma_band_logits))[dec.band_map][None, None, :, None]

    mag_a1 = (1.0 - g_ms) * mag_p + g_ms * mag_s
    z_a1 = mag_a1 * u_p + dec.residual_scale * r_ms
    y_a1 = ms_to_lr(istft_ms(z_a1, length=n_samples, n_fft=model.n_fft, hop=model.hop))

    gm_a3 = g_ms + gamma_bins * (1.0 - g_ms)
    mag_a3 = (1.0 - gm_a3) * mag_p + gm_a3 * mag_s
    z_a3 = mag_a3 * u_s
    y_a3 = ms_to_lr(istft_ms(z_a3, length=n_samples, n_fft=model.n_fft, hop=model.hop))
    return y_a1, y_a3, z_x_c, z_s_c


device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
br3_ckpt = torch.load(BR3_CKPT_PATH, map_location="cpu", weights_only=False)
cfg = br3_ckpt.get("inference_config", {{}})
br3_model = V5BlindRouteNet(
    hop=int(cfg.get("hop", 512)),
    gate_bias_init=float(cfg.get("gate_bias_init", -3.5)),
    u_deadzone_lo=float(cfg.get("u_deadzone_lo", 0.25)),
    u_deadzone_hi=float(cfg.get("u_deadzone_hi", 0.57)),
    gamma_init_hi=float(cfg.get("gamma_init_hi", 1.2657)),
    use_iter_gamma=bool(cfg.get("use_iter_gamma", False)),
).to(device)
br3_model.load_state_dict(br3_ckpt["model"], strict=True)
br3_model.eval()

t0 = time.time()
nan_count = 0


@torch.no_grad()
def precompute_split(rows, split_name: str):
    global nan_count
    ds = PilotFull5sDataset(rows, DATA_DIR)
    dl = DataLoader(ds, batch_size={int(args.extract_batch_size)}, shuffle=False, num_workers=2, pin_memory=True)
    feats_all, u_all, g_all, wu_all, wg_all, sr_all, sm_all = [], [], [], [], [], [], []
    flat2_list, sid_list, src_list, deg_list = [], [], [], []
    for b_idx, (x_np_t, s_np_t, c_np_t, flat2_b, sids, srcs, degs) in enumerate(dl):
        x_t = x_np_t.to(device, non_blocking=True)
        s_t = s_np_t.to(device, non_blocking=True)
        c_t = c_np_t.to(device, non_blocking=True)
        rms_x_raw = torch.sqrt(torch.mean(x_t.float() ** 2, dim=(-2, -1)) + 1e-8)

        x_in, s_in, scale, raw_stats = compute_track_norm(x_t, s_t)
        c_in = c_t / scale
        y_a1, y_a3, z_x_c, z_s_c = render_a1_a3_from_br3(br3_model, x_in, s_in, raw_stats)

        feats = extract_standalone_blind_features(x_in, s_in, z_x_c, z_s_c, rms_x_raw=rms_x_raw)
        targs = compute_v5_action_targets(
            y_a1,
            y_a3,
            s_in,
            c_in,
            w_low=float({args.w_low}),
            w_eq=float({args.w_eq}),
            b0_route=float({args.b0_route}),
            tau_route=float({args.tau_route}),
            tau_mag=float({args.tau_mag}),
        )
        if not torch.isfinite(feats).all() or not torch.isfinite(targs["u_act"]).all() or not torch.isfinite(targs["g_act"]).all():
            nan_count += 1

        feats_all.append(feats.cpu())
        u_all.append(targs["u_act"].cpu())
        g_all.append(targs["g_act"].cpu())
        wu_all.append(targs["w_route"].cpu())
        wg_all.append(targs["w_mag"].cpu())
        sr_all.append(targs["s_route"].cpu())
        sm_all.append(targs["s_mag"].cpu())
        flat2_list.extend([float(v) for v in flat2_b])
        sid_list.extend(list(sids))
        src_list.extend(list(srcs))
        deg_list.extend(list(degs))
        if (b_idx + 1) % 50 == 0 or (b_idx + 1) == len(dl):
            print(f"  Precompute {{split_name}}: {{len(sid_list)}}/{{len(rows)}} in {{time.time() - t0:.1f}}s", flush=True)

    return {{
        "feats": torch.cat(feats_all, dim=0),
        "u_act": torch.cat(u_all, dim=0),
        "g_act": torch.cat(g_all, dim=0),
        "w_route": torch.cat(wu_all, dim=0),
        "w_mag": torch.cat(wg_all, dim=0),
        "s_route": torch.cat(sr_all, dim=0),
        "s_mag": torch.cat(sm_all, dim=0),
        "flat2": np.array(flat2_list, dtype=np.float64),
        "sids": sid_list,
        "srcs": src_list,
        "degs": deg_list,
    }}


tr_cache = precompute_split(train_rows, "train")
va_cache = precompute_split(val_rows, "val")
del br3_model
torch.cuda.empty_cache()
print(f"Precompute finished in {{time.time() - t0:.1f}}s | nan_batches={{nan_count}}", flush=True)


def split_bucket_means(cache):
    dsets = [set(d.split("|")) for d in cache["degs"]]
    rev = np.array([bool(ds & REVERB_TAGS) for ds in dsets])
    clip = np.array(["clip" in ds for ds in dsets])
    nrnc = (~rev) & (~clip)
    um = cache["u_act"].numpy().mean(axis=(1, 2))
    gm = cache["g_act"].numpy().mean(axis=(1, 2))
    return {{
        "all_u": float(um.mean()),
        "rev_u": float(um[rev].mean()),
        "clip_u": float(um[clip].mean()),
        "nrnc_u": float(um[nrnc].mean()),
        "all_g": float(gm.mean()),
        "rev_g": float(gm[rev].mean()),
    }}


tr_means = split_bucket_means(tr_cache)
va_means = split_bucket_means(va_cache)
print(f"Target means train={{tr_means}} | val={{va_means}}", flush=True)

torch.manual_seed(SEED)
head = V5IterUtilityNet(in_dim=28, hid=64).to(device)
n_params = sum(p.numel() for p in head.parameters())
opt = torch.optim.AdamW(head.parameters(), lr={float(args.lr)}, weight_decay=1e-4)
sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max={int(args.epochs)}, eta_min=1e-5)
tr_dl = DataLoader(
    TensorDataset(tr_cache["feats"], tr_cache["u_act"], tr_cache["g_act"], tr_cache["w_route"], tr_cache["w_mag"]),
    batch_size={int(args.batch_size)},
    shuffle=True,
)
va_f = va_cache["feats"].to(device)
va_u = va_cache["u_act"].to(device)
va_g = va_cache["g_act"].to(device)
va_wu = va_cache["w_route"].to(device)
va_wg = va_cache["w_mag"].to(device)

best_val = float("inf")
best_ep = 0
best_state = None
hist = []

for ep in range(1, {int(args.epochs)} + 1):
    head.train()
    tr_loss_acc, tr_n = 0.0, 0
    for bf, bu, bg, bwu, bwg in tr_dl:
        bf, bu, bg = bf.to(device), bu.to(device), bg.to(device)
        bwu, bwg = bwu.to(device), bwg.to(device)
        opt.zero_grad(set_to_none=True)
        ul, gl = head.forward_dual(bf)
        wbce_u = (bwu * F.binary_cross_entropy_with_logits(ul, bu, reduction="none")).sum() / torch.clamp(bwu.sum(), min=1e-6)
        wbce_g = (bwg * F.binary_cross_entropy_with_logits(gl, bg, reduction="none")).sum() / torch.clamp(bwg.sum(), min=1e-6)
        pu = torch.sigmoid(ul)
        pg = torch.sigmoid(gl)
        ltv = torch.abs(pu[:, 1:, :] - pu[:, :-1, :]).mean() + 0.5 * torch.abs(pg[:, 1:, :] - pg[:, :-1, :]).mean()
        loss = wbce_u + 0.5 * wbce_g + float({args.lambda_tv}) * ltv
        loss.backward()
        torch.nn.utils.clip_grad_norm_(head.parameters(), 5.0)
        opt.step()
        bs_c = bf.shape[0]
        tr_loss_acc += float((wbce_u + 0.5 * wbce_g).item()) * bs_c
        tr_n += bs_c
    sched.step()

    head.eval()
    with torch.no_grad():
        vu_l, vg_l = head.forward_dual(va_f)
        v_wbce_u = float(((va_wu * F.binary_cross_entropy_with_logits(vu_l, va_u, reduction="none")).sum() / torch.clamp(va_wu.sum(), min=1e-6)).item())
        v_wbce_g = float(((va_wg * F.binary_cross_entropy_with_logits(vg_l, va_g, reduction="none")).sum() / torch.clamp(va_wg.sum(), min=1e-6)).item())
        v_tot = v_wbce_u + 0.5 * v_wbce_g
        pu_v = torch.sigmoid(vu_l)
        pg_v = torch.sigmoid(vg_l)
        v_wmae_u = float(((va_wu * torch.abs(pu_v - va_u)).sum() / torch.clamp(va_wu.sum(), min=1e-6)).item())
        v_wmae_g = float(((va_wg * torch.abs(pg_v - va_g)).sum() / torch.clamp(va_wg.sum(), min=1e-6)).item())
    hist.append({{"ep": ep, "tr_wbce": tr_loss_acc / tr_n, "val_wbce": v_tot, "val_wbce_u": v_wbce_u, "val_wbce_g": v_wbce_g, "val_wmae_u": v_wmae_u, "val_wmae_g": v_wmae_g}})
    if v_tot < best_val:
        best_val = v_tot
        best_ep = ep
        best_state = {{k: v.detach().cpu().clone() for k, v in head.state_dict().items()}}

head.load_state_dict(best_state)
head.eval()
print(f"V5-Iter1-U params={{n_params}} | best_ep={{best_ep}} | best_val_wbce={{best_val:.4f}}", flush=True)

with torch.no_grad():
    vu_l, vg_l = head.forward_dual(va_f)
    pu_np = torch.sigmoid(vu_l).cpu().numpy()
    pg_np = torch.sigmoid(vg_l).cpu().numpy()

u_targ = va_cache["u_act"].numpy()
g_targ = va_cache["g_act"].numpy()
wu_np = va_cache["w_route"].numpy()
wg_np = va_cache["w_mag"].numpy()

deg_sets = [set(d.split("|")) for d in va_cache["degs"]]
is_rev = np.array([bool(ds & REVERB_TAGS) for ds in deg_sets], dtype=bool)
is_miss = np.array([sid in REV_MISS_IDS for sid in va_cache["sids"]], dtype=bool)
has_clip = np.array(["clip" in ds for ds in deg_sets], dtype=bool)
has_comp = np.array(["comp" in ds for ds in deg_sets], dtype=bool)
flat2_v = va_cache["flat2"]
nr = ~is_rev
nr_lin = nr & (~has_clip)
nr_noclip = nr & (~has_clip)
sevc = nr & has_clip & (flat2_v >= 0.05)


def cell_spearman(pred_a, targ_a, mask=None):
    p = (pred_a[mask] if mask is not None else pred_a).reshape(-1)
    t = (targ_a[mask] if mask is not None else targ_a).reshape(-1)
    return float(spearmanr(p, t).statistic)


pu_clip = pu_np.mean(axis=(1, 2))
pg_clip = pg_np.mean(axis=(1, 2))
rev_nr = is_rev | nr_lin
miss_nr = (is_rev & is_miss) | nr_lin
sevc_nr = sevc | nr_lin

val_quantiles = {{str(q): round(float(v), 4) for q, v in zip([10, 25, 50, 75, 80, 85, 90, 95], np.percentile(pu_clip, [10, 25, 50, 75, 80, 85, 90, 95]))}}
metrics = {{
    "n_params": n_params,
    "best_ep": best_ep,
    "best_val_wbce": round(best_val, 4),
    "global_spearman_u": round(cell_spearman(pu_np, u_targ, None), 4),
    "reverb_spearman_u": round(cell_spearman(pu_np, u_targ, is_rev), 4),
    "clip_spearman_u": round(cell_spearman(pu_np, u_targ, has_clip), 4),
    "nr_noclip_spearman_u": round(cell_spearman(pu_np, u_targ, nr_noclip), 4),
    "global_spearman_g": round(cell_spearman(pg_np, g_targ, None), 4),
    "reverb_spearman_g": round(cell_spearman(pg_np, g_targ, is_rev), 4),
    "auroc_rev_mean": round(exact_auroc(is_rev[rev_nr], pu_clip[rev_nr]), 4),
    "auroc_miss_mean": round(exact_auroc((is_rev & is_miss)[miss_nr], pu_clip[miss_nr]), 4),
    "auroc_sevclip_mean": round(exact_auroc(sevc[sevc_nr], pu_clip[sevc_nr]), 4),
    "fpr_nr_lin_u05": round(float((pu_clip[nr_lin] >= 0.5).mean()), 4),
    "fpr_comp_u05": round(float((pu_clip[nr & has_comp & (~has_clip)] >= 0.5).mean()), 4),
    "pred_mean_rev_u": round(float(pu_clip[is_rev].mean()), 4),
    "pred_mean_clip_u": round(float(pu_clip[has_clip].mean()), 4),
    "pred_mean_nrnc_u": round(float(pu_clip[nr_noclip].mean()), 4),
    "pred_mean_rev_g": round(float(pg_clip[is_rev].mean()), 4),
    "pred_mean_nrnc_g": round(float(pg_clip[nr_noclip].mean()), 4),
    "unlabeled_val_u_quantiles": val_quantiles,
}}

out_dir = Path("/kaggle/working/out/v5_iter1_u")
out_dir.mkdir(parents=True, exist_ok=True)
torch.save(
    {{"state_dict": best_state, "epoch": best_ep, "params": n_params, "in_dim": 28, "dual_head": True, "br3_sha256": BR3_SHA256}},
    out_dir / "iter1_u.pt",
)
with (out_dir / "val_per_clip.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["sample_id", "source_id", "degs", "flat2", "u_act_mean", "g_act_mean", "u_iter_mean", "g_iter_mean"])
    ut_m = u_targ.mean(axis=(1, 2))
    gt_m = g_targ.mean(axis=(1, 2))
    for i in range(len(val_rows)):
        w.writerow([va_cache["sids"][i], va_cache["srcs"][i], va_cache["degs"][i], f"{{flat2_v[i]:.6f}}", f"{{ut_m[i]:.6f}}", f"{{gt_m[i]:.6f}}", f"{{pu_clip[i]:.6f}}", f"{{pg_clip[i]:.6f}}"])

summary = {{
    "elapsed_sec": round(time.time() - t0, 1),
    "nan_count": nan_count,
    "br3_sha256": BR3_SHA256,
    "train_target_means": tr_means,
    "val_target_means": va_means,
    "metrics": metrics,
    "history_tail": hist[-5:],
}}
(out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
print("V5_ITER1_U_SUMMARY:", json.dumps(metrics), flush=True)
print("V5_ITER1_U_DONE", flush=True)
'''

    full_script = header + models_src + "\n" + phase_src + "\n" + v5_src + "\n" + driver
    script_path = k_dir / "train_v5_iter1_u.py"
    script_path.write_text(full_script, encoding="utf-8")
    py_compile.compile(str(script_path), doraise=True)
    script_size = script_path.stat().st_size
    if script_size >= 900_000:
        raise RuntimeError(f"Generated script too large ({script_size} bytes >= 900000)")

    meta = {
        "id": f"{owner}/{args.k_slug}",
        "title": args.k_slug,
        "code_file": "train_v5_iter1_u.py",
        "language": "python",
        "kernel_type": "script",
        "is_private": True,
        "enable_gpu": True,
        "enable_tpu": False,
        "enable_internet": False,
        "dataset_sources": [ds_ref, ckpt_ds_ref],
        "competition_sources": [],
        "kernel_sources": [],
        "model_sources": [],
    }
    (k_dir / "kernel-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    if args.dry_run:
        print(f"DRY_RUN verified py_compile cleanly ({script_size} bytes): {script_path}", flush=True)
        return

    for attempt in range(5):
        try:
            api.kernels_push(str(k_dir))
            break
        except Exception as e:
            print(f"kernels_push retry {attempt + 1}: {e}", flush=True)
            time.sleep(15)
    print(f"Pushed {owner}/{args.k_slug} ({script_size} bytes)!", flush=True)


if __name__ == "__main__":
    main()
