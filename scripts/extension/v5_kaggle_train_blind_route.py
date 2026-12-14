"""Push Kaggle GPU kernel for Phase 2 (V5-BlindRoute): Label-free & PQ-free decoupled routing with frozen V5-Stage1-U."""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import py_compile
import time
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def get_api(line_idx: int = 1) -> tuple[KaggleApi, str]:
    lines = [l.strip() for l in Path("C:/Users/ADMIN/.kaggle/access_token.txt").read_text().splitlines() if l.strip()]
    os.environ["KAGGLE_API_TOKEN"] = lines[line_idx]
    from kaggle.api.kaggle_api_extended import KaggleApi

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
    ap.add_argument("--account-line", type=int, default=1, help="1 = tietietie")
    ap.add_argument("--ds-slug", default="aajayagh/sonicmaster-v4-pilot-5s")
    ap.add_argument("--k-slug", default="sonicmaster-v5-blind-route-pilot")
    ap.add_argument("--out-name", default="v5_blind_route")
    ap.add_argument(
        "--u-ckpt",
        type=Path,
        default=ROOT / "artifacts" / "10_extension" / "v5" / "v5_stage1_u" / "out" / "v5_stage1_u" / "standalone_u.pt",
    )
    ap.add_argument("--epochs", type=int, default=20)
    ap.add_argument("--stage2-epoch", type=int, default=11)
    ap.add_argument("--batch-size", type=int, default=12)
    ap.add_argument("--grad-accum", type=int, default=1)
    ap.add_argument("--gate-bias-init", type=float, default=-3.5)
    ap.add_argument("--gamma-init-hi", type=float, default=0.0)
    ap.add_argument("--gamma-lr-mult", type=float, default=1.0)
    ap.add_argument("--lambda-ms", type=float, default=0.45)
    ap.add_argument("--lambda-g", type=float, default=0.002)
    ap.add_argument("--u-deadzone-lo", type=float, default=0.25)
    ap.add_argument("--u-deadzone-hi", type=float, default=0.75)
    ap.add_argument("--local-comp-eta", type=float, default=0.0)
    b6 = ap.add_mutually_exclusive_group()
    b6.add_argument("--uniform-comp", action="store_true")
    b6.add_argument("--ctf-local-comp", action="store_true")
    ap.add_argument("--use-iter-gamma", action="store_true")
    ap.add_argument("--fixed-gamma-one", action="store_true")
    ap.add_argument("--mounted-clean-radar", action="store_true")
    ap.add_argument("--lr", type=float, default=5e-4)
    ap.add_argument("--seed", type=int, default=20261201)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    if (args.uniform_comp or args.ctf_local_comp) and (args.local_comp_eta <= 0.0 or args.use_iter_gamma):
        ap.error("The B6 controls require positive local-comp-eta and the standalone radar")

    if args.fixed_gamma_one and (args.use_iter_gamma or args.ctf_local_comp):
        ap.error("Fixed gamma is for standalone blind routing")
    if not args.mounted_clean_radar and not args.u_ckpt.is_file():
        raise FileNotFoundError(f"Missing frozen V5-Stage1-U checkpoint: {args.u_ckpt}")
    u_raw = b"" if args.mounted_clean_radar else args.u_ckpt.read_bytes()
    u_sha256 = hashlib.sha256(u_raw).hexdigest()
    u_b64 = base64.b64encode(zlib.compress(u_raw, level=9)).decode("ascii")

    k_dir = ROOT / "artifacts" / "10_extension" / "v5" / f"kaggle_kernel_{args.out_name}"
    k_dir.mkdir(parents=True, exist_ok=True)

    if args.dry_run:
        owner = "dryrun"
    else:
        api, owner = get_api(args.account_line)
    ds_ref = args.ds_slug if "/" in args.ds_slug else f"{owner}/{args.ds_slug}"

    models_src = _strip_extension_imports((ROOT / "scripts" / "extension" / "v4_models.py").read_text(encoding="utf-8"))
    losses_src = _strip_extension_imports((ROOT / "scripts" / "extension" / "v4_losses.py").read_text(encoding="utf-8"))
    phase_src = _strip_extension_imports((ROOT / "scripts" / "extension" / "v4_8_phase_utility.py").read_text(encoding="utf-8"))
    v5_src = _strip_extension_imports((ROOT / "scripts" / "extension" / "v5_core.py").read_text(encoding="utf-8"))

    header = (
        "from __future__ import annotations\n\n"
        "import os\n"
        'os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")\n\n'
    )

    driver = f'''
import base64, hashlib, json, random, time, zipfile, zlib
from pathlib import Path
import numpy as np
import torch
from torch.utils.data import DataLoader, Dataset

SEED = {int(args.seed)}
random.seed(SEED)
np.random.seed(SEED)
torch.manual_seed(SEED)
torch.cuda.manual_seed_all(SEED)

U_CKPT_SHA256 = {u_sha256!r}
U_CKPT_ZLIB_B64 = {u_b64!r}

u_deadzone_lo, u_deadzone_hi = {float(args.u_deadzone_lo)}, {float(args.u_deadzone_hi)}
if {args.mounted_clean_radar!r}:
    (receipt,) = Path("/kaggle/input").rglob("clean_radar.json")
    radar = json.loads(receipt.read_text())
    u_ckpt_path = receipt.with_name("standalone_u.pt")
    u_bytes = u_ckpt_path.read_bytes()
    U_CKPT_SHA256 = radar["checkpoint_sha256"]
    u_deadzone_lo, u_deadzone_hi = radar["u_deadzone_lo"], radar["u_deadzone_hi"]
    if (radar["n_train"], radar["n_val"], radar["validation_clips"]) != (2940, 560, 560) or not (
        0 <= u_deadzone_lo < u_deadzone_hi <= 1
    ):
        raise ValueError("Invalid C3 radar receipt")
else:
    u_bytes = zlib.decompress(base64.b64decode(U_CKPT_ZLIB_B64.encode("ascii")))
    u_ckpt_path = Path("/kaggle/working/standalone_u.pt")
    u_ckpt_path.write_bytes(u_bytes)
got_sha = hashlib.sha256(u_bytes).hexdigest()
if got_sha != U_CKPT_SHA256:
    raise RuntimeError(f"Embedded standalone_u.pt SHA-256 mismatch: {{got_sha}} != {{U_CKPT_SHA256}}")
print(f"Verified embedded standalone_u.pt sha256={{got_sha[:16]}}... bytes={{len(u_bytes)}}", flush=True)

INPUT_ROOT = Path("/kaggle/input")
DATA_DIR = Path(os.environ["SC203_PILOT_DIR"]) if "SC203_PILOT_DIR" in os.environ else None
for _ in range(60):
    if DATA_DIR is not None:
        break
    found = list(INPUT_ROOT.rglob("pilot_meta.json"))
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

meta = json.loads((DATA_DIR / "pilot_meta.json").read_text())
print(f"Loaded meta: train={{len(meta['train_rows'])}} val={{len(meta['val_rows'])}}", flush=True)

CHUNK_SAMPLES = 44100 * 4
REVERB_TAGS = {{"small", "big", "mix", "real"}}
CTF_LOCAL_COMP = {args.ctf_local_comp!r}


@torch.no_grad()
@torch.amp.autocast("cuda", enabled=False)
def ctf_loss_diagnostics(x_in, s_in, raw_stats, diag):
    z_x = stft_ms(lr_to_ms(x_in), n_fft=2048, hop=512).to(torch.complex64)
    z_s = stft_ms(lr_to_ms(s_in), n_fft=2048, hop=512).to(torch.complex64)
    rms_x = torch.exp(raw_stats[:, 0].float())
    feats = extract_standalone_blind_features(x_in.float(), s_in.float(), z_x, z_s, rms_x_raw=rms_x)
    u_wb = torch.sigmoid(loss_radar.utility_net(feats))
    u_loc = upsample_gate_to_stft(u_wb, n_frames=z_x.shape[-1], band_map_4=loss_radar.band_map_4)
    span = max(loss_radar.u_deadzone_hi - loss_radar.u_deadzone_lo, 1e-4)
    u_eff = torch.clamp((u_loc - loss_radar.u_deadzone_lo) / span, 0.0, 1.0)
    diag["u_eff_tf"] = u_eff
    diag["u_eff_clip"] = u_eff.mean(dim=(1, 2, 3))
    diag["gm_eff_mean"] = (diag["g_mean_M"] + diag["g_mean_S"]) * 0.5
    diag["gamma_mean"] = u_eff.new_zeros(())


class PilotCropDataset(Dataset):
    def __init__(self, rows, data_dir: Path, train: bool):
        self.rows = rows
        self.data_dir = data_dir
        self.train = train

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, idx):
        r = self.rows[idx]
        sid = r["sample_id"]
        src = r["source_id"]
        z = np.load(self.data_dir / "clips" / f"{{sid}}.npz")
        x_np = z["x"].astype(np.float32)
        s_np = z["s"].astype(np.float32)
        rx = float(z["rms_x"])
        rs = float(z["rms_s"])
        c_np = np.load(self.data_dir / "clean" / f"{{src}}.npy").astype(np.float32)

        n = min(x_np.shape[-1], s_np.shape[-1], c_np.shape[-1])
        if n > CHUNK_SAMPLES:
            st = random.randint(0, n - CHUNK_SAMPLES) if self.train else (n - CHUNK_SAMPLES) // 2
            en = st + CHUNK_SAMPLES
            x_np, s_np, c_np = x_np[:, st:en], s_np[:, st:en], c_np[:, st:en]

        x_t = torch.from_numpy(x_np)
        s_t = torch.from_numpy(s_np)
        c_t = torch.from_numpy(c_np)

        scale = max(rs, 1e-8)
        g_align = float(np.clip(rs / max(rx, 1e-8), 0.1, 16.0))
        x_in = (x_t * g_align) / scale
        s_in = s_t / scale
        c_in = c_t / scale
        gain_norm = float(np.clip(20.0 * np.log10(max(rs, 1e-8) / max(rx, 1e-8)) / 24.0, -2.0, 2.0))
        raw_stats = torch.tensor([np.log(rx + 1e-8), np.log(rs + 1e-8), gain_norm], dtype=torch.float32)
        return x_in, s_in, c_in, raw_stats, r["degradation_types"]


def run_epoch(model, loader, criterion, eq_loss_fn, local_comp_fn, optimizer, scaler, device, stage: int, grad_accum: int = 1):
    is_train = optimizer is not None
    model.train(is_train)
    sums = {{}}
    nb = 0
    nan_count = 0
    rev_ueff, nonrev_ueff = [], []
    rev_gmeff, nonrev_gmeff = [], []
    n_batches = len(loader)
    eff_accum = max(1, int(grad_accum)) if is_train else 1

    for step_idx, (x_in, s_in, c_in, raw_stats, deg_strs) in enumerate(loader):
        x_in = x_in.to(device, non_blocking=True)
        s_in = s_in.to(device, non_blocking=True)
        c_in = c_in.to(device, non_blocking=True)
        raw_stats = raw_stats.to(device, non_blocking=True)

        if is_train and (step_idx % eff_accum == 0):
            optimizer.zero_grad(set_to_none=True)

        with torch.set_grad_enabled(is_train):
            with torch.amp.autocast(device_type="cuda", enabled=True):
                y_hat, diag = model.forward_normalized(x_in, s_in, raw_stats)
            if CTF_LOCAL_COMP:
                ctf_loss_diagnostics(x_in, s_in, raw_stats, diag)

            w_comp_global = 0.0 if local_comp_fn is not None else 0.5
            loss, parts = criterion(
                y_hat,
                c_in,
                diag,
                stage=stage,
                lambda_ms={float(args.lambda_ms)},
                lambda_g={float(args.lambda_g)},
                lambda_w=0.005,
                lambda_kl=0.25,
                lambda_hf=0.0,
                lambda_br=0.0,
                w_comp=w_comp_global,
                w_wav=0.5,
                lambda_mod=0.25,
                rev_target=diag["u_eff_clip"].detach(),
                lambda_rev=0.0,
            )
            if local_comp_fn is not None:
                l_comp_loc = local_comp_fn(y_hat.float(), c_in.float(), diag["u_eff_tf"])
                loss = loss + 0.5 * l_comp_loc
                parts["l_comp"] = float(l_comp_loc.item())
            l_eq = eq_loss_fn(y_hat.float(), c_in.float())
            loss = loss + 0.40 * l_eq
            if not torch.isfinite(loss):
                nan_count += 1
                raise RuntimeError(f"Non-finite loss detected at step {{step_idx}}")
            parts["l_eq"] = float(l_eq.item())
            parts["total"] = float(loss.item())

        clip_rate_val = float((y_hat.detach().abs() >= 0.999).float().mean().item())
        for k, v in parts.items():
            sums[k] = sums.get(k, 0.0) + v
        for k, v in diag.items():
            if v.ndim == 0:
                sums[k] = sums.get(k, 0.0) + float(v.item())
        sums["clip_rate"] = sums.get("clip_rate", 0.0) + clip_rate_val
        if not is_train:
            is_rev = [bool(set(ds.split("|")) & REVERB_TAGS) for ds in deg_strs]
            u_items = diag["u_eff_clip"].detach().cpu().tolist()
            for r_flag, uv in zip(is_rev, u_items):
                if r_flag:
                    rev_ueff.append(uv)
                else:
                    nonrev_ueff.append(uv)
            if any(is_rev):
                rev_gmeff.append(float(diag["gm_eff_mean"].item()))
            if not all(is_rev):
                nonrev_gmeff.append(float(diag["gm_eff_mean"].item()))
        nb += 1

        if is_train:
            scaler.scale(loss / float(eff_accum)).backward()
            step_now = ((step_idx + 1) % eff_accum == 0) or ((step_idx + 1) == n_batches)
            if step_now:
                scaler.unscale_(optimizer)
                torch.nn.utils.clip_grad_norm_([p for p in model.parameters() if p.requires_grad], 2.0)
                scaler.step(optimizer)
                scaler.update()

        del y_hat, loss
    out_d = {{k: v / max(1, nb) for k, v in sums.items()}}
    out_d["nan_count"] = nan_count
    if rev_ueff:
        out_d["val_u_eff_rev"] = float(np.mean(rev_ueff))
    if nonrev_ueff:
        out_d["val_u_eff_nr"] = float(np.mean(nonrev_ueff))
    if rev_gmeff:
        out_d["val_gm_eff_rev_batches"] = float(np.mean(rev_gmeff))
    if nonrev_gmeff:
        out_d["val_gm_eff_nr_batches"] = float(np.mean(nonrev_gmeff))
    return out_d


device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
OUT_NAME = {args.out_name!r}
out_dir = Path(f"/kaggle/working/out/{{OUT_NAME}}")
out_dir.mkdir(parents=True, exist_ok=True)

ds_tr = PilotCropDataset(meta["train_rows"], DATA_DIR, True)
ds_va = PilotCropDataset(meta["val_rows"], DATA_DIR, False)
dl_tr = DataLoader(ds_tr, batch_size={int(args.batch_size)}, shuffle=True, num_workers=2, pin_memory=True, drop_last=True)
dl_va = DataLoader(ds_va, batch_size={int(args.batch_size)}, shuffle=False, num_workers=2, pin_memory=True)

if CTF_LOCAL_COMP:
    model = V5BaseCTFNet(hop=512, gate_bias_init={float(args.gate_bias_init)}).to(device)
route_model = V5BlindRouteNet(
    hop=512,
    gate_bias_init={float(args.gate_bias_init)},
    u_deadzone_lo=u_deadzone_lo,
    u_deadzone_hi=u_deadzone_hi,
    gamma_init_hi={float(args.gamma_init_hi)},
    use_iter_gamma={bool(args.use_iter_gamma)},
    fixed_gamma_one={args.fixed_gamma_one!r},
)
route_model.load_utility_checkpoint(u_ckpt_path)
if CTF_LOCAL_COMP:
    # Retain only the frozen utility head and spectral band map for the loss.
    loss_radar = route_model.requires_grad_(False).eval()
    loss_radar.utility_net.to(device)
    loss_radar.band_map_4 = loss_radar.band_map_4.to(device)
else:
    model = route_model.to(device)

trainable_params = [p for p in model.parameters() if p.requires_grad]
gamma_param_names = {{"gamma_band_logits", "gamma_cond_scale"}}
gamma_params = [p for n, p in model.named_parameters() if p.requires_grad and n in gamma_param_names]
other_params = [p for n, p in model.named_parameters() if p.requires_grad and n not in gamma_param_names]
frozen_params = [p for p in route_model.utility_net.parameters()]
assert all(not p.requires_grad for p in frozen_params)
print(
    f"=== {{OUT_NAME}} params: {{count_parameters_breakdown(model)}} | "
    f"trainable={{sum(p.numel() for p in trainable_params)}} | "
    f"frozen_u={{sum(p.numel() for p in frozen_params)}} | "
    f"gate_bias={float(args.gate_bias_init)} gamma_hi={float(args.gamma_init_hi)} "
    f"gamma_lr_mult={float(args.gamma_lr_mult)} lambda_ms={float(args.lambda_ms)} lambda_g={float(args.lambda_g)} "
    f"u_dz=[{{u_deadzone_lo}},{{u_deadzone_hi}}] local_comp_eta={float(args.local_comp_eta)} ===",
    flush=True,
)

criterion = HybridV4Loss().to(device)
eq_loss_fn = MultiBandSpectralRatioLoss().to(device)
local_comp_fn = LocalUtilityComplexLoss(
    n_fft=2048, hop=512, eta={float(args.local_comp_eta)}, uniform={args.uniform_comp!r},
).to(device) if {float(args.local_comp_eta)} > 0.0 else None
opt = torch.optim.AdamW(
    [
        {{"params": other_params, "lr": {float(args.lr)}, "weight_decay": 1e-4}},
        {{"params": gamma_params, "lr": {float(args.lr) * float(args.gamma_lr_mult)}, "weight_decay": 0.0}},
    ]
)
EPOCHS = {int(args.epochs)}
STAGE2_EP = {int(args.stage2_epoch)}
sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=EPOCHS, eta_min=1e-5)
scaler = torch.amp.GradScaler("cuda")

best_s2_score = float("inf")
best_s2_ep = 0
total_nans = 0
hist = []

for ep in range(1, EPOCHS + 1):
    t_ep = time.time()
    stage = 2 if ep >= STAGE2_EP else 1
    tr_s = run_epoch(model, dl_tr, criterion, eq_loss_fn, local_comp_fn, opt, scaler, device, stage, grad_accum={int(args.grad_accum)})
    va_s = run_epoch(model, dl_va, criterion, eq_loss_fn, local_comp_fn, None, None, device, stage, grad_accum=1)
    sched.step()
    dt = time.time() - t_ep
    total_nans += int(tr_s.get("nan_count", 0)) + int(va_s.get("nan_count", 0))

    val_score = (
        va_s["l_stft"]
        + 0.5 * va_s.get("l_kl", 0.0)
        + 0.5 * va_s.get("l_mod", 0.0)
        + 0.40 * va_s.get("l_eq", 0.0)
        + {float(args.lambda_ms)} * va_s.get("l_ms", 0.0)
    )
    va_s["sel_score"] = val_score
    hist.append({{"epoch": ep, "stage": stage, "sec": round(dt, 1), "train": tr_s, "val": va_s}})
    print(
        f"[{{OUT_NAME}} Ep {{ep:02d}}/{{EPOCHS}} S{{stage}}] {{dt:.1f}}s "
        f"tr={{tr_s['l_stft']:.4f}} va={{va_s['l_stft']:.4f}} kl={{va_s['l_kl']:.4f}} "
        f"mod={{va_s['l_mod']:.4f}} eq={{va_s['l_eq']:.4f}} ms={{va_s.get('l_ms', 0.0):.4f}} "
        f"uRev={{va_s.get('val_u_eff_rev', 0.0):.3f}} uNR={{va_s.get('val_u_eff_nr', 0.0):.3f}} "
        f"gm={{va_s['gm_eff_mean']:.4f}} gM={{va_s['g_mean_M']:.4f}} gam={{va_s['gamma_mean']:.3f}} score={{val_score:.4f}}",
        flush=True,
    )

    ckpt_obj = {{
        "epoch": ep,
        "variant": OUT_NAME,
        "model": model.state_dict(),
        "val": va_s,
        "inference_config": {{
            "hop": 512,
            "gate_bias_init": {float(args.gate_bias_init)},
            "u_deadzone_lo": u_deadzone_lo,
            "u_deadzone_hi": u_deadzone_hi,
            "gamma_init_hi": {float(args.gamma_init_hi)},
            "use_iter_gamma": {bool(args.use_iter_gamma)},
            "fixed_gamma_one": {args.fixed_gamma_one!r},
            "chunk_sec": 8.0,
            "ctf_local_comp": CTF_LOCAL_COMP,
        }},
    }}
    torch.save(ckpt_obj, out_dir / "last.pt")
    if stage >= 2 and val_score < best_s2_score:
        best_s2_score = val_score
        best_s2_ep = ep
        torch.save(ckpt_obj, out_dir / "best.pt")

if not (out_dir / "best.pt").is_file():
    torch.save(ckpt_obj, out_dir / "best.pt")

# Parity verification on validation item 0 (with same blind rms_s match)
model.eval()
with torch.no_grad():
    r0 = meta["val_rows"][0]
    z0 = np.load(DATA_DIR / "clips" / f"{{r0['sample_id']}}.npz")
    x0 = torch.from_numpy(z0["x"].astype(np.float32)).unsqueeze(0).to(device)
    s0 = torch.from_numpy(z0["s"].astype(np.float32)).unsqueeze(0).to(device)
    x_in, s_in, sc, raw_st = compute_track_norm(x0, s0)
    y_norm, _ = model.forward_normalized(x_in, s_in, raw_st)
    y_a = y_norm * sc
    rms_s = torch.sqrt(torch.mean(s0.float() ** 2) + 1e-12)
    rms_y = torch.sqrt(torch.mean(y_a.float() ** 2) + 1e-12)
    if not CTF_LOCAL_COMP and rms_s > 1e-6 and rms_y > 1e-6:
        y_a = y_a * (rms_s / rms_y).to(y_a.dtype)
    y_trk, _ = model.forward_track(x0, s0, chunk_sec=8.0, overlap_ratio=0.5)
    parity_diff = float(torch.max(torch.abs(y_a - y_trk)).item())
    print(f"Parity check max_abs_diff = {{parity_diff:.3e}} | best_s2_ep = {{best_s2_ep}} | nans={{total_nans}}", flush=True)
    if parity_diff >= 1e-4:
        raise RuntimeError(f"Parity FAILED: {{parity_diff}}")

(out_dir / "history.json").write_text(
    json.dumps(
        {{
            "best_ep": best_s2_ep,
            "best_score": best_s2_score,
            "parity_max_abs_diff": parity_diff,
            "nan_count": total_nans,
            "u_ckpt_sha256": U_CKPT_SHA256,
            "local_comp_eta": {float(args.local_comp_eta)},
            "uniform_comp": {args.uniform_comp!r},
            "ctf_local_comp": CTF_LOCAL_COMP,
            "history": hist,
        }},
        indent=2,
    )
)
print("V5_BLIND_ROUTE_DONE", flush=True)
'''

    full_script = header + models_src + "\n" + losses_src + "\n" + phase_src + "\n" + v5_src + "\n" + driver
    script_path = k_dir / "train_v5_blind_route.py"
    script_path.write_text(full_script, encoding="utf-8")
    py_compile.compile(str(script_path), doraise=True)
    script_size = script_path.stat().st_size
    if script_size >= 900_000:
        raise RuntimeError(f"Generated script too large for Kaggle script limit ({script_size} bytes >= 900000)")

    meta = {
        "id": f"{owner}/{args.k_slug}",
        "title": args.k_slug,
        "code_file": "train_v5_blind_route.py",
        "language": "python",
        "kernel_type": "script",
        "is_private": True,
        "enable_gpu": True,
        "enable_tpu": False,
        "enable_internet": False,
        "dataset_sources": [ds_ref],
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
