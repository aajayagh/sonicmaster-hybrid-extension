"""Push Kaggle GPU kernel for Phase 1 (V5-Base-CTF): Peer Learned Complex TF Fusion Baseline.

100% label-free & PQ-free training of V5BaseCTFNet (~1.95M) from scratch on Pilot Train (2,800)
using MR-STFT + CompComplex L1 + Wav L1 + MelKL + ModSpec + MultiBandEQ (+ Stage 2 Stereo + Reg),
matching Hybrid-v4 backbone size without decoupled phase routing or reverb/HF heads.
"""
from __future__ import annotations

import argparse
import json
import os
import py_compile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def get_api(line_idx: int = 2) -> tuple[KaggleApi, str]:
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
    ap.add_argument("--account-line", type=int, default=2, help="2 = lquangnhtt")
    ap.add_argument("--ds-slug", default="aajayagh/sonicmaster-v4-pilot-5s")
    ap.add_argument("--k-slug", default="sonicmaster-v5-base-ctf-pilot")
    ap.add_argument("--epochs", type=int, default=20)
    ap.add_argument("--stage2-epoch", type=int, default=13)
    ap.add_argument("--batch-size", type=int, default=12)
    ap.add_argument("--grad-accum", type=int, default=1)
    ap.add_argument("--gate-bias-init", type=float, default=-3.5)
    ap.add_argument("--lr", type=float, default=5e-4)
    ap.add_argument("--seed", type=int, default=20261201)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    k_dir = ROOT / "artifacts" / "10_extension" / "v5" / "kaggle_kernel_v5_base_ctf"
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
import json, random, time, zipfile
from pathlib import Path
import numpy as np
import torch
from torch.utils.data import DataLoader, Dataset

SEED = {int(args.seed)}
random.seed(SEED)
np.random.seed(SEED)
torch.manual_seed(SEED)
torch.cuda.manual_seed_all(SEED)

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


def run_epoch(model, loader, criterion, eq_loss_fn, optimizer, scaler, device, stage: int, grad_accum: int = 1):
    is_train = optimizer is not None
    model.train(is_train)
    sums = {{}}
    nb = 0
    rev_g_m, nonrev_g_m = [], []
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

            loss, parts = criterion(
                y_hat,
                c_in,
                diag,
                stage=stage,
                lambda_ms=0.20,
                lambda_g=0.002,
                lambda_w=0.005,
                lambda_kl=0.25,
                lambda_hf=0.0,
                lambda_br=0.0,
                w_comp=0.5,
                w_wav=0.5,
                lambda_mod=0.25,
                rev_target=None,
                lambda_rev=0.0,
            )
            l_eq = eq_loss_fn(y_hat.float(), c_in.float())
            loss = loss + 0.25 * l_eq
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
            if any(is_rev):
                rev_g_m.append(float(diag["g_mean_M"].item()))
            if not all(is_rev):
                nonrev_g_m.append(float(diag["g_mean_M"].item()))
        nb += 1

        if is_train:
            scaler.scale(loss / float(eff_accum)).backward()
            step_now = ((step_idx + 1) % eff_accum == 0) or ((step_idx + 1) == n_batches)
            if step_now:
                scaler.unscale_(optimizer)
                torch.nn.utils.clip_grad_norm_(model.parameters(), 2.0)
                scaler.step(optimizer)
                scaler.update()

        del y_hat, loss
    out_d = {{k: v / max(1, nb) for k, v in sums.items()}}
    if rev_g_m:
        out_d["val_gM_rev_batches"] = float(np.mean(rev_g_m))
    if nonrev_g_m:
        out_d["val_gM_nr_batches"] = float(np.mean(nonrev_g_m))
    return out_d


device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
out_dir = Path("/kaggle/working/out/v5_base_ctf")
out_dir.mkdir(parents=True, exist_ok=True)

ds_tr = PilotCropDataset(meta["train_rows"], DATA_DIR, True)
ds_va = PilotCropDataset(meta["val_rows"], DATA_DIR, False)
dl_tr = DataLoader(ds_tr, batch_size={int(args.batch_size)}, shuffle=True, num_workers=2, pin_memory=True, drop_last=True)
dl_va = DataLoader(ds_va, batch_size={int(args.batch_size)}, shuffle=False, num_workers=2, pin_memory=True)

model = V5BaseCTFNet(hop=512, gate_bias_init={float(args.gate_bias_init)}).to(device)
print(f"=== V5BaseCTFNet params: {{count_parameters_breakdown(model)}} ===", flush=True)

criterion = HybridV4Loss().to(device)
eq_loss_fn = MultiBandSpectralRatioLoss().to(device)
opt = torch.optim.AdamW(model.parameters(), lr={float(args.lr)}, weight_decay=1e-4)
EPOCHS = {int(args.epochs)}
STAGE2_EP = {int(args.stage2_epoch)}
sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=EPOCHS, eta_min=1e-5)
scaler = torch.amp.GradScaler("cuda")

best_s2_score = float("inf")
best_s2_ep = 0
hist = []

for ep in range(1, EPOCHS + 1):
    t_ep = time.time()
    stage = 2 if ep >= STAGE2_EP else 1
    tr_s = run_epoch(model, dl_tr, criterion, eq_loss_fn, opt, scaler, device, stage, grad_accum={int(args.grad_accum)})
    va_s = run_epoch(model, dl_va, criterion, eq_loss_fn, None, None, device, stage, grad_accum=1)
    sched.step()
    dt = time.time() - t_ep

    val_score = (
        va_s["l_stft"]
        + 0.5 * va_s.get("l_kl", 0.0)
        + 0.5 * va_s.get("l_mod", 0.0)
        + 0.25 * va_s.get("l_eq", 0.0)
        + 0.25 * va_s.get("l_ms", 0.0)
    )
    va_s["sel_score"] = val_score
    hist.append({{"epoch": ep, "stage": stage, "sec": round(dt, 1), "train": tr_s, "val": va_s}})
    print(
        f"[v5_base_ctf Ep {{ep:02d}}/{{EPOCHS}} S{{stage}}] {{dt:.1f}}s "
        f"tr={{tr_s['l_stft']:.4f}} va={{va_s['l_stft']:.4f}} kl={{va_s['l_kl']:.4f}} "
        f"mod={{va_s['l_mod']:.4f}} eq={{va_s['l_eq']:.4f}} ms={{va_s.get('l_ms', 0.0):.4f}} "
        f"gM={{va_s['g_mean_M']:.4f}} gS={{va_s['g_mean_S']:.4f}} score={{val_score:.4f}}",
        flush=True,
    )

    ckpt_obj = {{
        "epoch": ep,
        "variant": "v5_base_ctf",
        "model": model.state_dict(),
        "val": va_s,
        "inference_config": {{"hop": 512, "gate_bias_init": {float(args.gate_bias_init)}, "chunk_sec": 8.0}},
    }}
    torch.save(ckpt_obj, out_dir / "last.pt")
    if stage >= 2 and val_score < best_s2_score:
        best_s2_score = val_score
        best_s2_ep = ep
        torch.save(ckpt_obj, out_dir / "best.pt")

if not (out_dir / "best.pt").is_file():
    torch.save(ckpt_obj, out_dir / "best.pt")

# Parity verification on validation item 0
model.eval()
with torch.no_grad():
    r0 = meta["val_rows"][0]
    z0 = np.load(DATA_DIR / "clips" / f"{{r0['sample_id']}}.npz")
    x0 = torch.from_numpy(z0["x"].astype(np.float32)).unsqueeze(0).to(device)
    s0 = torch.from_numpy(z0["s"].astype(np.float32)).unsqueeze(0).to(device)
    x_in, s_in, sc, raw_st = compute_track_norm(x0, s0)
    y_norm, _ = model.forward_normalized(x_in, s_in, raw_st)
    y_trk, _ = model.forward_track(x0, s0, chunk_sec=8.0, overlap_ratio=0.5)
    parity_diff = float(torch.max(torch.abs(y_norm * sc - y_trk)).item())
    print(f"Parity check max_abs_diff = {{parity_diff:.3e}} | best_s2_ep = {{best_s2_ep}}", flush=True)
    if parity_diff >= 1e-4:
        raise RuntimeError(f"Parity FAILED: {{parity_diff}}")

(out_dir / "history.json").write_text(json.dumps({{"best_ep": best_s2_ep, "best_score": best_s2_score, "parity_max_abs_diff": parity_diff, "history": hist}}, indent=2))
print("V5_BASE_CTF_DONE", flush=True)
'''

    full_script = header + models_src + "\n" + losses_src + "\n" + phase_src + "\n" + v5_src + "\n" + driver
    script_path = k_dir / "train_v5_base_ctf.py"
    script_path.write_text(full_script, encoding="utf-8")
    py_compile.compile(str(script_path), doraise=True)

    meta = {
        "id": f"{owner}/{args.k_slug}",
        "title": args.k_slug,
        "code_file": "train_v5_base_ctf.py",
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
