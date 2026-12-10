"""Fit B4 target controls and the B5 matched global radar on the preregistered pilot."""

import argparse
import csv
import json
from pathlib import Path
import time

import numpy as np
import torch
import torch.nn.functional as F
from scipy.stats import spearmanr
from torch.utils.data import DataLoader, Dataset, TensorDataset

from scripts.extension.v4_models import istft_ms, lr_to_ms, ms_to_lr, stft_ms
from scripts.extension.v4_8_phase_utility import _macro_slices_1025
from scripts.extension.v5_b3_predictive import SEED, SPLIT, pilot_root, validate
from scripts.extension.v5_core import (
    StandaloneBlindUtilityNet,
    compute_v5_counterfactual_targets,
    extract_standalone_blind_features,
)
from scripts.extension.v5_global_radar import GlobalUtilityNet
from scripts.extension.v5_pilot_val_mismatch_audit import (
    extract_v5_components,
    render_from_route,
)

REVERB = {"small", "big", "mix", "real"}
ARMS = (
    "hard",
    "raw_soft",
    "spectral_relative",
    "predictor_teacher",
    "action_pair",
    "global",
)


def spearman_point(prediction, target):
    """A constant or singleton sample has no rank correlation. Store JSON null."""
    if prediction.shape != target.shape or prediction.ndim != 1:
        raise ValueError("Spearman requires paired vectors")
    if not (np.isfinite(prediction).all() and np.isfinite(target).all()):
        raise ValueError("Nonfinite pilot predictions or targets")
    if prediction.size < 2 or np.ptp(prediction) == 0 or np.ptp(target) == 0:
        return None
    return float(spearmanr(prediction, target).statistic)


class PilotWindows(Dataset):
    def __init__(self, root, rows):
        self.root, self.rows = root, rows

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, i):
        r = self.rows[i]
        with np.load(
            self.root / "clips" / (r["sample_id"] + ".npz"), allow_pickle=False
        ) as z:
            x, s = z["x"].astype("f4"), z["s"].astype("f4")
        c = np.load(
            self.root / "clean" / (r["source_id"] + ".npy"), allow_pickle=False
        ).astype("f4")
        if x.shape != s.shape or x.shape != c.shape or x.shape != (2, 220500):
            raise ValueError("Unexpected pilot crop: " + r["sample_id"])
        return x, s, c


def log_cells(wave, clean_log, nwin):
    z = stft_ms(lr_to_ms(wave), n_fft=2048, hop=512)
    err = (torch.log1p(z.abs()) - clean_log).abs()
    # Equal-duration cells on the canonical 5-second crop and the four radar bands.
    pooled = [
        F.adaptive_avg_pool1d(err[:, :, lo:hi].mean((1, 2))[:, None], nwin)[:, 0]
        for lo, hi in _macro_slices_1025()
    ]
    return torch.stack(pooled, -1), err.mean((1, 2, 3))


@torch.no_grad()
def labels_and_features(model, x, s, c):
    comp = extract_v5_components(model, x, s)
    xn, sn, cn = comp["x_in"], comp["s_in"], c / comp["sc"]
    zx = stft_ms(lr_to_ms(xn))
    zs = stft_ms(lr_to_ms(sn))
    feat = extract_standalone_blind_features(
        xn, sn, zx, zs, rms_x_raw=(x.square().mean((-1, -2)) + 1e-8).sqrt()
    )
    mod = compute_v5_counterfactual_targets(xn, sn, cn)
    p = ms_to_lr(
        istft_ms(
            comp["f_w"] + comp["residual_scale"] * comp["r_ms"], length=x.shape[-1]
        )
    )
    keep = render_from_route(comp, model, 0.0, comp["g_ms"], 1.0)[0]
    route = render_from_route(
        comp, model, 1.0, comp["g_ms"] + comp["gamma_bins"] * (1.0 - comp["g_ms"]), 0.0
    )[0]
    actions = compute_v5_counterfactual_targets(keep, route, cn)
    diff = lambda t: t["d_hm_p"] - t["d_hm_s"] + 0.5 * (t["d_lm_p"] - t["d_lm_s"])
    raw = diff(mod)
    nwin = raw.shape[1]
    clean_log = torch.log1p(stft_ms(lr_to_ms(cn)).abs())
    dp, _ = log_cells(xn, clean_log, nwin)
    ds, _ = log_cells(sn, clean_log, nwin)
    _, lp = log_cells(keep, clean_log, nwin)
    _, ls = log_cells(route, clean_log, nwin)
    values = dict(
        features=feat,
        weights=mod["weights"],
        local=mod["u_star"],
        global_target=mod["u_star"],
        hard=(raw > 0).float(),
        raw_soft=torch.sigmoid(raw / 0.08),
        spectral_relative=torch.sigmoid(((dp - ds) / (dp + ds + 1e-8)) / 0.08),
        predictor_teacher=compute_v5_counterfactual_targets(p, sn, cn)["u_star"],
        action_pair=actions["u_star"],
        delta_logmag=lp - ls,
        delta_modulation=diff(actions),
    )
    if not all(torch.isfinite(v).all() for v in values.values()):
        raise ValueError("Nonfinite frozen radar target")
    return values


def prepare(model, root, rows, device):
    data = {}
    dl = DataLoader(
        PilotWindows(root, rows), batch_size=4, num_workers=2, shuffle=False
    )
    for i, (x, s, c) in enumerate(dl):
        batch = labels_and_features(model, x.to(device), s.to(device), c.to(device))
        for k, t in batch.items():
            data.setdefault(k, []).append(t.cpu())
        if (i + 1) % 100 == 0:
            print("Prepared crops", (i + 1) * 4, flush=True)
    return {k: torch.cat(t) for k, t in data.items()}


def fit(arm, train, val, device):
    torch.manual_seed(SEED)
    torch.cuda.manual_seed_all(SEED)
    model = (GlobalUtilityNet() if arm == "global" else StandaloneBlindUtilityNet()).to(
        device
    )
    if sum(p.numel() for p in model.parameters()) != 92473:
        raise ValueError("Unmatched radar capacity")
    target = "global_target" if arm == "global" else arm
    train_set = TensorDataset(train["features"], train[target], train["weights"])
    loader = DataLoader(train_set, batch_size=64, shuffle=True)
    opt = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, 40, eta_min=1e-5)
    vx, vy, vw = (val[k].to(device) for k in ("features", target, "weights"))
    best = float("inf")
    history = []
    for epoch in range(1, 41):
        model.train()
        for features, y, w in loader:
            features, y, w = (v.to(device) for v in (features, y, w))
            logits = model(features)
            bce = F.binary_cross_entropy_with_logits(logits, y, reduction="none")
            loss = (bce * w).sum() / w.sum().clamp_min(1e-6)
            loss = loss + 0.05 * torch.diff(logits.sigmoid(), dim=1).abs().mean()
            if not torch.isfinite(loss):
                raise ValueError("Nonfinite radar loss")
            opt.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(
                model.parameters(), 5.0, error_if_nonfinite=True
            )
            opt.step()
        sched.step()
        model.eval()
        with torch.inference_mode():
            pv = model(vx)
            error = float(
                (
                    F.binary_cross_entropy_with_logits(pv, vy, reduction="none") * vw
                ).sum()
                / vw.sum()
            )
        if not np.isfinite(error):
            raise ValueError(f"Nonfinite validation BCE for {arm} at epoch {epoch}")
        history.append(error)
        if error < best:
            best, ep = error, epoch
            state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
    model.load_state_dict(state)
    model.eval()
    return (
        model,
        dict(state_dict=state, epoch=ep, params=92473, target=target, seed=SEED),
        history,
    )


def run(root, out, phase, screen_dev=False):
    from scripts.v36 import inference

    ordered = json.loads((root / "pilot_meta.json").read_text())
    validate(ordered, json.loads(SPLIT.read_text())["pilot"])
    device = torch.device("cuda")
    frozen = inference.load_v3(device="cuda")
    torch.cuda.synchronize(device)
    started = time.monotonic()
    tr = prepare(frozen, root, ordered["train_rows"], device)
    va = prepare(frozen, root, ordered["val_rows"], device)
    torch.cuda.synchronize(device)
    feature_seconds = time.monotonic() - started
    out.mkdir(parents=True, exist_ok=True)
    rows = ordered["val_rows"]
    result = {}
    scores = {}
    for arm in ("local", *ARMS[:-1]) if phase == "b4" else ("local", "global"):
        if arm == "local":
            model = frozen.utility_net.eval()
        else:
            torch.cuda.synchronize(device)
            started = time.monotonic()
            model, state, hist = fit(arm, tr, va, device)
            torch.cuda.synchronize(device)
            fit_seconds = time.monotonic() - started
            torch.save(state, out / (arm + ".pt"))
            result[arm] = dict(
                best_epoch=state["epoch"],
                val_wbce=hist,
                parameters=state["params"],
                fit_and_validation_seconds=fit_seconds,
            )
        with torch.inference_mode():
            logits = model(va["features"].to(device)).cpu()
            prob = logits.sigmoid()
            weights = va["weights"]
            weight_sum = weights.sum()
            if weight_sum <= 0:
                raise ValueError("No active Pilot Val targets")
            radar_error = {}
            own_target = "local" if arm == "global" else arm
            for target in dict.fromkeys(("local", own_target)):
                labels = va[target]
                bce = F.binary_cross_entropy_with_logits(
                    logits, labels, reduction="none"
                )
                radar_error[target] = {
                    "weighted_bce": float((weights * bce).sum() / weight_sum),
                    "weighted_mae": float(
                        (weights * (prob - labels).abs()).sum() / weight_sum
                    ),
                }
            probs = prob.numpy()
        scores[arm] = probs.mean((1, 2))
        groups = {}
        is_rev = np.array(
            [bool(set(r["degradation_types"].split("|")) & REVERB) for r in rows]
        )
        for name, mask in (
            ("all", np.ones(len(rows), dtype=bool)),
            ("reverb", is_rev),
            ("other", ~is_rev),
        ):
            clip = scores[arm][mask]
            mod = va["delta_modulation"].numpy()[mask]
            groups[name] = dict(
                n=int(mask.sum()),
                rho_modulation=spearman_point(clip, mod.mean((1, 2))),
                rho_logmag=spearman_point(clip, va["delta_logmag"].numpy()[mask]),
                rho_cell_modulation=spearman_point(probs[mask].ravel(), mod.ravel()),
            )
        result.setdefault(arm, dict(parameters=92473)).update(
            radar_error=radar_error, action_benefit=groups
        )
        print(arm, groups["reverb"], flush=True)
    with (out / "pilot_val.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            ["sample_id", "source_id", "delta_logmag", "delta_modulation", *scores]
        )
        for i, r in enumerate(rows):
            writer.writerow(
                [
                    r["sample_id"],
                    r["source_id"],
                    float(va["delta_logmag"][i]),
                    float(va["delta_modulation"][i].mean()),
                    *[float(v[i]) for v in scores.values()],
                ]
            )
    (out / "radar.json").write_text(
        json.dumps(
            dict(
                phase=phase,
                results=result,
                seed=SEED,
                device=torch.cuda.get_device_name(device),
                shared_feature_seconds=feature_seconds,
                action_scope="B1 render definitions recomputed on the same active 5 s crop as each prediction.",
            ),
            indent=2,
            allow_nan=False,
        )
        + "\n"
    )

    if screen_dev:
        screen(phase, out)


def screen(phase, out):
    """Change only the utility head in frozen v3 and render the full Dev cohort."""
    from scripts.extension.v5_plan_dev_render import render
    from scripts.v36 import dev_infer, inference

    dev_rows = json.loads(dev_infer.MANIFEST.read_text())
    ids = {r["sample_id"] for r in dev_rows}
    dev_infer.extract("dev", dev_rows, ids)
    dev_infer.extract("a0", dev_rows, ids)
    frozen_path = inference.TEMP / "v3.pt"
    if inference.sha(frozen_path) != inference.V3:
        raise ValueError("Unexpected Stage 2 checkpoint")
    original = torch.load(frozen_path, map_location="cpu", weights_only=True)
    scope = ARMS[:-1] if phase == "b4" else ("global",)
    for arm in scope:
        head_file = out / (arm + ".pt")
        head = torch.load(head_file, map_location="cpu", weights_only=True)
        label = phase + "_screen_" + arm
        state = dict(original["model"])
        allowed = {k for k in state if k.startswith("utility_net.")}
        replacement = {"utility_net." + k: v for k, v in head["state_dict"].items()}
        if replacement.keys() != allowed or head["params"] != 92473:
            raise ValueError("Unexpected radar tensors")
        state.update(replacement)
        cfg = dict(original["inference_config"], global_radar=(arm == "global"))
        derived = dict(
            model=state,
            epoch=original["epoch"],
            inference_config=cfg,
            frozen_stage2_sha256=inference.V3,
            radar_sha256=inference.sha(head_file),
        )
        checkpoint = out / (label + ".pt")
        torch.save(derived, checkpoint)
        render(checkpoint, label, out, dev_infer.STAGE, dev_infer.STAGE)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("b4", "b5"))
    parser.add_argument("--data", type=Path)
    parser.add_argument("--screen-dev", action="store_true")
    args = parser.parse_args()
    run(
        pilot_root(args.data),
        Path("/kaggle/working") / args.phase,
        args.phase,
        args.screen_dev,
    )
