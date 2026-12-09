"""Evaluate pilot radars on B1's original 5–10 s windows and post-render action gains."""

import argparse
import csv
import json
from pathlib import Path

import numpy as np
import soundfile as sf
import torch

from scripts.extension.v4_alignment import align_teacher_to_input
from scripts.extension.v5_core import V5BlindRouteNet, StandaloneBlindUtilityNet
from scripts.extension.v5_global_radar import GlobalUtilityNet
from scripts.extension.v5_lock_confirm import ROOT, OUT, sha256
from scripts.extension.v5_plan_dev_score import atomic_json, atomic_vectors
from scripts.extension.v5_radar_controls import labels_and_features, spearman_point

B1 = OUT.parent / "v3_action_audit/extended/per_clip.csv"
HISTORICAL = B1.parent / "action_benefit.json"
MODES = ("hard", "raw_soft", "spectral_relative", "predictor_teacher", "action_pair")
SIZE = 5 * 44100
SEED = 20261119


def actions():
    with B1.open(newline="") as f:
        rows = list(csv.DictReader(f))
    split = json.loads(
        (ROOT / "artifacts/10_extension/v4/pilot_splits.json").read_text()
    )["pilot"]
    expected = {f"{src}_deg{i}" for src in split["val_sources"] for i in range(1, 8)}
    if len(rows) != 560 or {r["sample_id"] for r in rows} != expected:
        raise ValueError("B1 roster differs from Pilot Val")
    return rows


def original_model():
    info = json.loads((OUT / "protocol.json").read_text())["checkpoints"][
        "blind_route_v3"
    ]
    path = ROOT / info["path"]
    if sha256(path) != info["sha256"]:
        raise ValueError("Wrong v3 checkpoint")
    bundle = torch.load(path, map_location="cpu", weights_only=True)
    cfg = bundle["inference_config"]
    model = V5BlindRouteNet(
        **{
            k: cfg[k]
            for k in (
                "hop",
                "gate_bias_init",
                "gamma_init_hi",
                "u_deadzone_lo",
                "u_deadzone_hi",
            )
        }
    )
    model.load_state_dict(bundle["model"], strict=True)
    return model.eval(), info["sha256"]


def original_window(row, root):
    sid = row["sample_id"]
    src = row["source_id"]
    paths = [
        root / "input" / (sid + ".wav"),
        root / "A0" / (sid + ".wav"),
        root / "clean" / (src + ".wav"),
    ]
    infos = [sf.info(p) for p in paths]
    available = min(1320960, *(x.frames for x in infos))
    start = SIZE if available >= 2 * SIZE else 0
    count = min(SIZE, available - start)
    if count <= 0 or any(
        i.channels not in (1, 2) or i.samplerate != 44100 for i in infos
    ):
        raise ValueError("Unexpected B1 audio: " + sid)
    signals = []
    for path in paths:
        y, _ = sf.read(path, start=start, frames=count, dtype="float32", always_2d=True)
        if len(y) != count or not np.isfinite(y).all():
            raise ValueError("Invalid B1 extent: " + sid)
        if y.shape[1] == 1:
            y = np.repeat(y, 2, axis=1)
        signals.append(y.T.copy())
    x, s, c = signals
    s = align_teacher_to_input(x, s)
    if count < SIZE:
        x, s, c = [np.pad(a, ((0, 0), (0, SIZE - count))) for a in (x, s, c)]
    return x, s, c


def prepare(root, cache):
    rows = actions()
    model, digest = original_model()
    torch.set_num_threads(3)
    tensors = {}
    checks = []
    with torch.inference_mode():
        for off in range(0, len(rows), 4):
            batch = rows[off : off + 4]
            inputs = [
                torch.from_numpy(np.stack(group))
                for group in zip(*(original_window(r, root) for r in batch))
            ]
            v = labels_and_features(model, *inputs)
            pred = model.utility_net(v["features"]).sigmoid()
            for k, x in (
                ("features", v["features"]),
                ("gain", v["delta_modulation"]),
                ("active", v["weights"] > 0),
                ("local", pred),
            ):
                tensors.setdefault(k, []).append(x.cpu().numpy())
            x_hat = np.column_stack(
                [
                    pred.mean((1, 2)).numpy(),
                    v["delta_modulation"].mean((1, 2)).numpy(),
                    v["delta_logmag"].numpy(),
                ]
            )
            ref = np.array(
                [
                    [
                        float(r[k])
                        for k in ("u_wb_mean", "delta_modulation", "delta_logmag")
                    ]
                    for r in batch
                ]
            )
            checks.append(abs(x_hat - ref))
            if (off + len(batch)) % 80 == 0:
                print("B1", off + len(batch), "/560", flush=True)
    errors = np.concatenate(checks)
    maxima = errors.max(0)
    cache.mkdir(parents=True, exist_ok=True)
    verification = dict(
        cohort="B1 Pilot Val, original clip IDs, crop offsets, alignment and post-render targets",
        clips=len(rows),
        sources=len({r["source_id"] for r in rows}),
        archive_csv_sha256=sha256(B1),
        v3_checkpoint_sha256=digest,
        tolerance=1e-4,
        max_abs_error=dict(
            zip(("u_wb_mean", "delta_modulation", "delta_logmag"), maxima.tolist())
        ),
        all_three_within_tolerance=bool(np.all(maxima <= 1e-4)),
        primary_logmag_within_tolerance=bool(maxima[2] <= 1e-4),
        outside_tolerance={
            key: [
                {
                    "sample_id": rows[i]["sample_id"],
                    "absolute_error": float(errors[i, col]),
                }
                for i in np.flatnonzero(errors[:, col] > 1e-4)
            ]
            for col, key in enumerate(("u_wb_mean", "delta_modulation", "delta_logmag"))
        },
        clip_targets="Original B1 CSV for every clip. Recomputed cell gains are a separate diagnostic.",
    )
    atomic_json(cache / "b1_replay.json", verification)
    if not verification["primary_logmag_within_tolerance"]:
        raise ValueError("Primary B1 log-magnitude action gains failed replay")
    path = cache / "features.npz"
    atomic_vectors(
        path,
        ids=np.array([r["sample_id"] for r in rows]),
        **{k: np.concatenate(v) for k, v in tensors.items()},
    )
    verification["features_file_sha256"] = sha256(path)
    atomic_json(cache / "b1_replay.json", verification)
    print("B1 replay", verification["max_abs_error"], flush=True)


def tie_layout(values):
    order = np.argsort(values, kind="stable")
    starts = np.r_[0, np.flatnonzero(np.diff(values[order])) + 1]
    group = np.cumsum(np.isin(np.arange(len(order)), starts)) - 1
    inverse = np.empty_like(group)
    inverse[order] = group
    return order, starts, inverse


def ranks(layout, weights):
    order, starts, inverse = layout
    counts = np.add.reduceat(weights[:, order], starts, axis=1)
    ranks_sorted = np.cumsum(counts, axis=1) - 0.5 * counts + 0.5
    return ranks_sorted[:, inverse]


def correlations(x, y, source_index, draws):
    """Spearman for frequency-weighted rows, exactly re-ranking each bootstrap draw."""
    lx, ly = tie_layout(x), tie_layout(y)
    result = []
    for off in range(0, len(draws), 24):
        w = draws[off : off + 24][:, source_index]
        center = (w.sum(axis=1, keepdims=True) + 1.0) / 2.0
        a = ranks(lx, w) - center
        b = ranks(ly, w) - center
        den = np.sqrt((w * a * a).sum(1) * (w * b * b).sum(1))
        result.extend(
            np.divide(
                (w * a * b).sum(1), den, out=np.full(len(w), np.nan), where=den > 0
            )
        )
    return np.array(result)


def metric_summary(values):
    finite = values[1:][np.isfinite(values[1:])]
    return dict(
        spearman=float(values[0]) if np.isfinite(values[0]) else None,
        ci95=np.quantile(finite, [0.025, 0.975]).tolist() if len(finite) else None,
        valid_draws=len(finite),
    )


def evaluate(cache, head_dir, phase, out):
    rows = actions()
    verification = json.loads((cache / "b1_replay.json").read_text())
    if (
        not verification["primary_logmag_within_tolerance"]
        or sha256(cache / "features.npz") != verification["features_file_sha256"]
    ):
        raise ValueError("Invalid B1 replay")
    with np.load(cache / "features.npz", allow_pickle=False) as z:
        if z["ids"].tolist() != [r["sample_id"] for r in rows]:
            raise ValueError("B1 ID order changed")
        features = torch.from_numpy(z["features"])
        active = z["active"]
        gain = z["gain"]
        scores = {"local": z["local"]}
    heads = MODES if phase == "b4" else ("global",)
    sha = {}
    with torch.inference_mode():
        for name in heads:
            path = head_dir / (name + ".pt")
            ck = torch.load(path, map_location="cpu", weights_only=True)
            model = (
                GlobalUtilityNet() if name == "global" else StandaloneBlindUtilityNet()
            ).eval()
            model.load_state_dict(ck["state_dict"], strict=True)
            if (
                ck["params"] != 92473
                or sum(p.numel() for p in model.parameters()) != 92473
            ):
                raise ValueError("Unmatched radar")
            scores[name] = model(features).sigmoid().numpy()
            sha[name] = sha256(path)
    sources = np.array([r["source_id"] for r in rows])
    reports = {}
    for group, col in (
        ("all", None),
        ("reverb", "is_rev"),
        ("clip", "is_clip"),
        ("other", "is_nr_noclip"),
    ):
        mask = (
            np.ones(len(rows), dtype=bool)
            if not col
            else np.array([r[col] == "1" for r in rows])
        )
        unique, src_ix = np.unique(sources[mask], return_inverse=True)
        m = len(unique)
        g = np.random.default_rng(SEED).integers(m, size=(2000, m))
        draws = np.vstack(
            [np.ones(m, dtype=int), *[np.bincount(s, minlength=m) for s in g]]
        )
        active_rows = active[mask]
        cell_src = np.broadcast_to(src_ix[:, None, None], active_rows.shape)[
            active_rows
        ]
        comparison = {}
        for name, pred in scores.items():
            clip_pred = np.round(pred[mask].mean((1, 2)).astype(np.float64), 5)
            cols = {}
            for tag in ("modulation", "logmag"):
                delta = np.array(
                    [
                        float(r["delta_" + tag])
                        for r, v in zip(rows, mask, strict=True)
                        if v
                    ]
                )
                cols["clip_" + tag] = correlations(clip_pred, delta, src_ix, draws)
            cols["cell_modulation"] = correlations(
                pred[mask][active_rows], gain[mask][active_rows], cell_src, draws
            )
            comparison[name] = cols
        reports[group] = dict(
            sources=m,
            clips=int(mask.sum()),
            arms={
                name: {
                    k: metric_summary(v)
                    | {"delta_vs_local": metric_summary(v - comparison["local"][k])}
                    for k, v in rec.items()
                }
                for name, rec in comparison.items()
            },
        )
    out.mkdir(parents=True, exist_ok=True)
    result = dict(
        phase=phase,
        seed=SEED,
        unit="source_id",
        replicates=2000,
        head_hashes=sha,
        replay=verification,
        groups=reports,
    )
    if phase == "b4":

        def key(name):
            arm = reports["reverb"]["arms"][name]

            def ranking(metric):
                val = arm[metric]["spearman"]
                return -val if val is not None else float("inf")

            return (ranking("clip_logmag"), ranking("clip_modulation"), name)

        result["selected"] = [min(group, key=key) for group in (MODES[:3], MODES[3:])]
        flagged = {
            r["sample_id"]
            for records in verification["outside_tolerance"].values()
            for r in records
        }
        mask = np.array(
            [r["is_rev"] == "1" and r["sample_id"] not in flagged for r in rows]
        )
        archived = np.array([float(r["delta_logmag"]) for r in rows])[mask]
        modulation = np.array([float(r["delta_modulation"]) for r in rows])[mask]
        sensitivity = {}
        for name, pred in scores.items():
            values = np.round(pred[mask].mean((1, 2)).astype(np.float64), 5)

            sensitivity[name] = dict(
                logmag=spearman_point(values, archived),
                modulation=spearman_point(values, modulation),
            )

        def sensitivity_rank(name):
            a = sensitivity[name]
            return tuple(
                -a[k] if a[k] is not None else float("inf")
                for k in ("logmag", "modulation")
            ) + (name,)

        alt = [min(group, key=sensitivity_rank) for group in (MODES[:3], MODES[3:])]
        result["replay_sensitivity"] = dict(
            flagged=sorted(flagged),
            remaining_reverb_clips=int(mask.sum()),
            correlations=sensitivity,
            selected_without_flagged=alt,
            same_selection=(alt == result["selected"]),
        )
    atomic_json(out / "b1_action_audit.json", result)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("--audio", type=Path, required=True)
    p.add_argument("--cache", type=Path, required=True)
    p = sub.add_parser("evaluate")
    p.add_argument("--cache", type=Path, required=True)
    p.add_argument("--heads", type=Path, required=True)
    p.add_argument("--phase", choices=("b4", "b5"), required=True)
    p.add_argument("--out", type=Path, required=True)
    a = cli.parse_args()
    if a.cmd == "prepare":
        prepare(a.audio, a.cache)
    else:
        evaluate(a.cache, a.heads, a.phase, a.out)
