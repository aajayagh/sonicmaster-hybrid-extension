"""Push Kaggle GPU kernel for Phase 1 (V5-Stage1-U): Train & Evaluate StandaloneBlindUtilityNet vs GlobalClipPhaseHead.

100% label-free & zero-backbone-h: extracts 28-dim standalone blind features from (x, s) and
zero-crossing (offset=0.0) counterfactual utility targets combining high_mod (10-80 Hz) and
localized 2.0s low_mod (0.5-10 Hz) on Pilot Train (2,800) and evaluates strictly on Pilot Val (560).
"""
from __future__ import annotations

import argparse
import json
import os
import py_compile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REVERB_MISS_VAL_IDS = (
    "1150733_deg7", "1191136_deg5", "1194093_deg7", "1287790_deg7",
    "1341142_deg5", "1341142_deg6", "1341142_deg7", "1387523_deg5",
    "1507389_deg5", "152657_deg7", "1536427_deg7", "1698784_deg6",
    "1707452_deg5", "1860160_deg6", "1860160_deg7", "1911640_deg6",
    "1932941_deg5", "1941577_deg5", "1941577_deg7", "1997783_deg6",
    "873615_deg7", "937339_deg4", "937339_deg5",
)


def get_api(line_idx: int = 0) -> tuple[KaggleApi, str]:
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
    ap.add_argument("--account-line", type=int, default=0, help="0 = aajayagh")
    ap.add_argument("--ds-slug", default="aajayagh/sonicmaster-v4-pilot-5s")
    ap.add_argument("--k-slug", default="sonicmaster-v5-stage1-u-pilot")
    ap.add_argument("--epochs", type=int, default=40)
    ap.add_argument("--batch-size", type=int, default=64)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--lambda-tv", type=float, default=0.05)
    ap.add_argument("--w-low", type=float, default=0.5)
    ap.add_argument("--offset-b0", type=float, default=0.0)
    ap.add_argument("--temp-tau", type=float, default=0.08)
    ap.add_argument("--extract-batch-size", type=int, default=8)
    ap.add_argument("--seed", type=int, default=20261201)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    k_dir = ROOT / "artifacts" / "10_extension" / "v5" / "kaggle_kernel_v5_stage1_u"
    k_dir.mkdir(parents=True, exist_ok=True)

    if args.dry_run:
        owner = "dryrun"
    else:
        api, owner = get_api(args.account_line)
    ds_ref = args.ds_slug if "/" in args.ds_slug else f"{owner}/{args.ds_slug}"

    models_src = _strip_extension_imports((ROOT / "scripts" / "extension" / "v4_models.py").read_text(encoding="utf-8"))
    phase_src = _strip_extension_imports((ROOT / "scripts" / "extension" / "v4_8_phase_utility.py").read_text(encoding="utf-8"))
    v5_src = _strip_extension_imports((ROOT / "scripts" / "extension" / "v5_core.py").read_text(encoding="utf-8"))

    header = (
        "from __future__ import annotations\n\n"
        "import os\n"
        'os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")\n\n'
    )

    driver = f'''
import csv, json, random, time, zipfile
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

DATA_WAIT_ROOT = Path("/kaggle/input")
DATA_DIR = Path(os.environ["SC203_PILOT_DIR"]) if "SC203_PILOT_DIR" in os.environ else None
for _ in range(60):
    if DATA_DIR is not None:
        break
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


device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
t0 = time.time()
nan_count = 0


@torch.no_grad()
def precompute_split(rows, split_name: str):
    global nan_count
    ds = PilotFull5sDataset(rows, DATA_DIR)
    dl = DataLoader(ds, batch_size={int(args.extract_batch_size)}, shuffle=False, num_workers=2, pin_memory=True)
    feats_all, u_all, u_hm_all, w_all, srel_all, hmsrel_all = [], [], [], [], [], []
    flat2_list, sid_list, src_list, deg_list = [], [], [], []
    for b_idx, (x_np_t, s_np_t, c_np_t, flat2_b, sids, srcs, degs) in enumerate(dl):
        x_t = x_np_t.to(device, non_blocking=True)
        s_t = s_np_t.to(device, non_blocking=True)
        c_t = c_np_t.to(device, non_blocking=True)
        rms_x_raw = torch.sqrt(torch.mean(x_t.float() ** 2, dim=(-2, -1)) + 1e-8)

        x_in, s_in, scale, _ = compute_track_norm(x_t, s_t)
        c_in = c_t / scale
        z_x = stft_ms(lr_to_ms(x_in), n_fft=2048, hop=512).to(torch.complex64)
        z_s = stft_ms(lr_to_ms(s_in), n_fft=2048, hop=512).to(torch.complex64)

        feats = extract_standalone_blind_features(x_in, s_in, z_x, z_s, rms_x_raw=rms_x_raw)
        targs = compute_v5_counterfactual_targets(
            x_in,
            s_in,
            c_in,
            w_low=float({args.w_low}),
            offset_b0=float({args.offset_b0}),
            temp_tau=float({args.temp_tau}),
        )
        u_hm = torch.sigmoid((targs["hm_s_rel"] - float({args.offset_b0})) / float({args.temp_tau}))
        if not torch.isfinite(feats).all() or not torch.isfinite(targs["u_star"]).all():
            nan_count += 1

        feats_all.append(feats.cpu())
        u_all.append(targs["u_star"].cpu())
        u_hm_all.append(u_hm.cpu())
        w_all.append(targs["weights"].cpu())
        srel_all.append(targs["s_rel"].cpu())
        hmsrel_all.append(targs["hm_s_rel"].cpu())
        flat2_list.extend([float(v) for v in flat2_b])
        sid_list.extend(list(sids))
        src_list.extend(list(srcs))
        deg_list.extend(list(degs))
        if (b_idx + 1) % 50 == 0 or (b_idx + 1) == len(dl):
            print(f"  Precompute {{split_name}}: {{len(sid_list)}}/{{len(rows)}} in {{time.time() - t0:.1f}}s", flush=True)

    return {{
        "feats": torch.cat(feats_all, dim=0),
        "u_star": torch.cat(u_all, dim=0),
        "u_star_hm": torch.cat(u_hm_all, dim=0),
        "weights": torch.cat(w_all, dim=0),
        "s_rel": torch.cat(srel_all, dim=0),
        "hm_s_rel": torch.cat(hmsrel_all, dim=0),
        "flat2": np.array(flat2_list, dtype=np.float64),
        "sids": sid_list,
        "srcs": src_list,
        "degs": deg_list,
    }}


tr_cache = precompute_split(train_rows, "train")
va_cache = precompute_split(val_rows, "val")
print(f"Precompute finished in {{time.time() - t0:.1f}}s | nan_batches={{nan_count}}", flush=True)


def train_head(make_head_fn, name: str, tv_weight: float):
    torch.manual_seed(SEED)
    head = make_head_fn().to(device)
    n_params = sum(p.numel() for p in head.parameters())
    opt = torch.optim.AdamW(head.parameters(), lr={float(args.lr)}, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max={int(args.epochs)}, eta_min=1e-5)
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
                ltv = torch.abs(pr[:, 1:, :] - pr[:, :-1, :]).mean()
                loss = wbce + tv_weight * ltv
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
    lambda: StandaloneBlindUtilityNet(in_dim=28), "v5_stage1_standalone_u", float({args.lambda_tv})
)
if os.environ.get("SC203_CLEAN_RADAR") == "1":
    import hashlib

    if nan_count or not np.isfinite([row["val_wbce"] for row in local_hist]).all():
        raise RuntimeError("Nonfinite Stage 1 training")
    with torch.no_grad():
        scores = torch.sigmoid(local_head(va_cache["feats"].to(device))).mean(dim=(1, 2)).cpu().numpy()
    lo, hi = map(float, np.quantile(scores, [0.50, 0.85]))
    if not 0 <= lo < hi <= 1:
        raise ValueError("Invalid clean validation deadzone")
    out = Path("/kaggle/working/out/v5_stage1_u")
    out.mkdir(parents=True, exist_ok=True)
    checkpoint = out / "standalone_u.pt"
    torch.save(dict(state_dict=local_state, epoch=local_ep, params=local_params, in_dim=28), checkpoint)
    (out / "clean_radar.json").write_text(json.dumps(dict(
        u_deadzone_lo=lo, u_deadzone_hi=hi, validation_clips=len(scores),
        calibration="p50/p85 over clip means of unthresholded radar probabilities",
        checkpoint_sha256=hashlib.sha256(checkpoint.read_bytes()).hexdigest(),
        n_train=len(train_rows), n_val=len(val_rows), best_ep=local_ep, history=local_hist,
    ), indent=2, allow_nan=False))
    print(f"Clean radar complete: p50={{lo:.6f}} p85={{hi:.6f}}", flush=True)
    raise SystemExit(0)

global_head, global_state, global_hist, global_ep, global_params = train_head(
    lambda: GlobalClipPhaseHead(in_dim=28), "v5_stage1_global_u", 0.0
)

deg_sets = [set(d.split("|")) for d in va_cache["degs"]]
is_rev = np.array([bool(ds & REVERB_TAGS) for ds in deg_sets], dtype=bool)
is_miss = np.array([sid in REV_MISS_IDS for sid in va_cache["sids"]], dtype=bool)
has_clip = np.array(["clip" in ds for ds in deg_sets], dtype=bool)
has_comp = np.array(["comp" in ds for ds in deg_sets], dtype=bool)
has_punch = np.array(["punch" in ds for ds in deg_sets], dtype=bool)
flat2_v = va_cache["flat2"]
nr = ~is_rev
nr_lin = nr & (~has_clip)

masks_v = {{
    "all": np.ones(len(val_rows), dtype=bool),
    "reverb_all": is_rev,
    "reverb_det_7c": is_rev & (~is_miss),
    "reverb_miss_7c": is_rev & is_miss,
    "nonreverb_linear": nr_lin,
    "nonreverb_comp": nr & has_comp & (~has_clip),
    "nonreverb_punch": nr & has_punch & (~has_clip),
    "nonreverb_clip_all": nr & has_clip,
    "nonreverb_clip_light": nr & has_clip & (flat2_v < 0.05),
    "nonreverb_clip_severe": nr & has_clip & (flat2_v >= 0.05),
}}


def eval_targets_diag(srel_arr: np.ndarray, u_arr: np.ndarray):
    s_mean = srel_arr.mean(axis=(1, 2))
    u_mean = u_arr.mean(axis=(1, 2))
    rev_nr = masks_v["reverb_all"] | nr_lin
    miss_nr = masks_v["reverb_miss_7c"] | nr_lin
    sevc_nr = masks_v["nonreverb_clip_severe"] | nr_lin
    return {{
        "auroc_rev_mean": exact_auroc(masks_v["reverb_all"][rev_nr], s_mean[rev_nr]),
        "auroc_miss_mean": exact_auroc(masks_v["reverb_miss_7c"][miss_nr], s_mean[miss_nr]),
        "auroc_sevclip_mean": exact_auroc(masks_v["nonreverb_clip_severe"][sevc_nr], s_mean[sevc_nr]),
        "mean_u_by_group": {{g: float(u_mean[m].mean()) for g, m in masks_v.items() if m.any()}},
        "mean_srel_by_group": {{g: float(s_mean[m].mean()) for g, m in masks_v.items() if m.any()}},
    }}


target_diag = {{
    "v5_comb_w05": eval_targets_diag(va_cache["s_rel"].numpy(), va_cache["u_star"].numpy()),
    "hm_only_w00": eval_targets_diag(va_cache["hm_s_rel"].numpy(), va_cache["u_star_hm"].numpy()),
}}


def eval_head(head):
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
    p_max = prob_np.max(axis=(1, 2))
    rev_nr = masks_v["reverb_all"] | nr_lin
    miss_nr = masks_v["reverb_miss_7c"] | nr_lin
    sevc_nr = masks_v["nonreverb_clip_severe"] | nr_lin

    return {{
        "val_wbce": v_wbce,
        "val_wmae": v_wmae,
        "global_cell_spearman": global_spearman_cell,
        "within_clip_spearman_cell_rev": _within_clip_spearman(masks_v["reverb_all"], "cell"),
        "within_clip_spearman_cell_sevclip": _within_clip_spearman(masks_v["nonreverb_clip_severe"], "cell"),
        "within_clip_spearman_win_rev": _within_clip_spearman(masks_v["reverb_all"], "win"),
        "within_clip_spearman_win_sevclip": _within_clip_spearman(masks_v["nonreverb_clip_severe"], "win"),
        "auroc_rev_mean": exact_auroc(masks_v["reverb_all"][rev_nr], p_mean[rev_nr]),
        "auroc_miss_mean": exact_auroc(masks_v["reverb_miss_7c"][miss_nr], p_mean[miss_nr]),
        "auroc_sevclip_mean": exact_auroc(masks_v["nonreverb_clip_severe"][sevc_nr], p_mean[sevc_nr]),
        "auroc_rev_max": exact_auroc(masks_v["reverb_all"][rev_nr], p_max[rev_nr]),
        "fpr_nr_lin_u05": float((p_mean[nr_lin] >= 0.5).mean()),
        "fpr_comp_u05": float((p_mean[masks_v["nonreverb_comp"]] >= 0.5).mean()) if masks_v["nonreverb_comp"].any() else 0.0,
        "mean_u_by_group": {{g: float(p_mean[m].mean()) for g, m in masks_v.items() if m.any()}},
        "prob_np": prob_np,
    }}


ev_local = eval_head(local_head)
ev_global = eval_head(global_head)

out_dir = Path("/kaggle/working/out/v5_stage1_u")
out_dir.mkdir(parents=True, exist_ok=True)
torch.save({{"state_dict": local_state, "epoch": local_ep, "params": local_params, "in_dim": 28}}, out_dir / "standalone_u.pt")
torch.save({{"state_dict": global_state, "epoch": global_ep, "params": global_params, "in_dim": 28}}, out_dir / "global_u.pt")

summary = {{
    "seed": SEED,
    "n_train": len(train_rows),
    "n_val": len(val_rows),
    "nan_count": nan_count,
    "w_low": float({args.w_low}),
    "offset_b0": float({args.offset_b0}),
    "temp_tau": float({args.temp_tau}),
    "elapsed_total_sec": round(time.time() - t0, 1),
    "group_counts": {{g: int(m.sum()) for g, m in masks_v.items()}},
    "target_diag": target_diag,
    "v5_standalone_u": {{k: v for k, v in ev_local.items() if k != "prob_np"}} | {{"best_ep": local_ep, "params": local_params}},
    "v5_global_u": {{k: v for k, v in ev_global.items() if k != "prob_np"}} | {{"best_ep": global_ep, "params": global_params}},
    "train_history": {{"standalone_u": local_hist, "global_u": global_hist}},
}}
(out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

with (out_dir / "val_per_clip.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["sample_id", "source_id", "degs", "is_rev_miss_7c", "flat2", "u_star_mean", "u_star_hm_mean", "u_standalone_mean", "u_global_mean"])
    w.writeheader()
    ustar_m = va_cache["u_star"].numpy().mean(axis=(1, 2))
    ustar_hm_m = va_cache["u_star_hm"].numpy().mean(axis=(1, 2))
    for i in range(len(val_rows)):
        w.writerow({{
            "sample_id": va_cache["sids"][i],
            "source_id": va_cache["srcs"][i],
            "degs": va_cache["degs"][i],
            "is_rev_miss_7c": int(is_miss[i]),
            "flat2": float(flat2_v[i]),
            "u_star_mean": float(ustar_m[i]),
            "u_star_hm_mean": float(ustar_hm_m[i]),
            "u_standalone_mean": float(ev_local["prob_np"][i].mean()),
            "u_global_mean": float(ev_global["prob_np"][i].mean()),
        }})

print("V5_STAGE1_U_DONE", flush=True)
'''

    full_script = header + models_src + "\n" + phase_src + "\n" + v5_src + "\n" + driver
    script_path = k_dir / "train_stage1_u.py"
    script_path.write_text(full_script, encoding="utf-8")
    py_compile.compile(str(script_path), doraise=True)

    meta = {
        "id": f"{owner}/{args.k_slug}",
        "title": args.k_slug,
        "code_file": "train_stage1_u.py",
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
