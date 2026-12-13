"""Report pooled Dev FAD, waveform metrics, guards and paired uncertainty by source."""

import argparse
import csv
import json
from pathlib import Path

import numpy as np
from scipy import stats
from threadpoolctl import threadpool_limits

from scripts.extension.v5_confirm_score import fad_from_covariance
from scripts.extension.v5_lock_confirm import ROOT, sha256
from scripts.extension.v5_plan_dev_score import DEV, registered_rows, atomic_json
from scripts.v36.summarize_scores import GUARDS, REVERB, bca

REFERENCES = ("input", "A0", "base_ctf", "v3")
SEED = 20261119
B = 2000
METRICS = ("ssim", "kl1000", "pq")


class PooledFAD:
    """Weighted sample-covariance FAD with identical clean rows compressed exactly."""

    def __init__(self, clean, rendered):
        clean = np.asarray(clean, dtype=np.float64)
        rendered = np.asarray(rendered, dtype=np.float64)
        unique, self.index = np.unique(clean, return_inverse=True, axis=0)
        self.xx = unique @ unique.T
        self.yy = rendered @ rendered.T
        self.xy = unique @ rendered.T

    def __call__(self, weights):
        weights = np.asarray(weights, dtype=float)
        n = weights.sum()
        if n < 2:
            raise ValueError("FAD requires at least two embeddings")
        clean_counts = np.bincount(self.index, weights=weights, minlength=len(self.xx))
        ix = np.flatnonzero(clean_counts)
        iy = np.flatnonzero(weights)
        wx, wy = clean_counts[ix], weights[iy]
        px, py = wx / n, wy / n
        a = self.xx[np.ix_(ix, ix)]
        b = self.yy[np.ix_(iy, iy)]
        g = self.xy[np.ix_(ix, iy)]
        x2, y2 = px @ a @ px, py @ b @ py
        row, col = g @ py, px @ g
        xy = px @ row
        centered = g - row[:, None] - col[None, :] + xy
        singular = np.linalg.svd(
            np.sqrt(wx)[:, None] * centered * np.sqrt(wy)[None, :], compute_uv=False
        ).sum()
        mean_sq = x2 + y2 - 2 * xy
        cov = (wx @ np.diag(a) + wy @ np.diag(b) - n * (x2 + y2) - 2 * singular) / (
            n - 1
        )
        value = float(mean_sq + cov)
        if not np.isfinite(value) or value < -1e-6:
            raise ValueError("Invalid pooled FAD")
        return max(0.0, value)


def draw_weights(source_ids):
    sources, inv = np.unique(source_ids, return_inverse=True)
    m = len(sources)
    draws = np.random.default_rng(SEED).integers(m, size=(B, m))
    boots = np.stack([np.bincount(d, minlength=m) for d in draws])
    jack = 1 - np.eye(m, dtype=int)
    groups = 20 if m % 20 == 0 else m
    delete_group = np.ones((groups, m), dtype=int)
    blocks = np.split(np.random.default_rng(SEED).permutation(m), groups)
    for i, block in enumerate(blocks):
        delete_group[i, block] = 0
    weights = np.vstack([np.ones(m, dtype=int), boots, jack, delete_group])[:, inv]
    return weights, m, groups


def interval(d, n, groups, is_fad):
    point = float(d[0])
    boot = d[1 : B + 1]
    jack = d[B + 1 : B + 1 + n]
    out = bca(point, boot, jack)
    ci = out["ci95"]
    out["method"] = "paired source BCa"
    tails = np.sort(boot)
    if is_fad and (ci is None or ci[0] < tails[1] or ci[1] > tails[-2]):
        pseudo = groups * point - (groups - 1) * d[-groups:]
        center = float(pseudo.mean())
        half = float(stats.t.ppf(0.975, groups - 1) * stats.sem(pseudo))
        out.update(
            method="paired delete-group jackknife t",
            jackknife_estimate=center,
            bca_ci95=ci,
            ci95=[center - half, center + half],
            groups=groups,
        )
    return out


def selected(row, key):
    tags = set(row["degradations"])
    if key == "all":
        return True
    if key == "single":
        return len(tags) == 1
    if key == "multiple":
        return len(tags) > 1
    if key == "reverb":
        return bool(REVERB & tags)
    if key == "non_reverb":
        return not bool(REVERB & tags)
    return "clip" in tags


def read_scores(folder, ids, sources):
    with (folder / "per_clip.csv").open() as f:
        rows = list(csv.DictReader(f))
    if [r["sample_id"] for r in rows] != ids or [
        r["source_id"] for r in rows
    ] != sources:
        raise ValueError("Metric roster differs: " + str(folder))
    with np.load(folder / "embeddings.npz", allow_pickle=False) as z:
        if list(z["ids"]) != ids:
            raise ValueError("CLAP order differs")
        emb = z["values"].astype(np.float64)
    if emb.shape != (280, 512) or not np.isfinite(emb).all():
        raise ValueError("Invalid CLAP matrix")
    scores = {
        k: np.array([float(r[k]) if r[k] else np.nan for r in rows])
        for k in (*METRICS, "reverb_msd", *GUARDS)
    }
    if not all(np.isfinite(scores[k]).all() for k in METRICS):
        raise ValueError("Missing metric for " + str(folder))
    return rows, emb, scores


def historical_references():
    v5 = ROOT / "artifacts/10_extension/v5"
    w4 = json.loads((ROOT / "artifacts/v36/blind_prompt/summary.json").read_text())[
        "groups"
    ]["all"]["arms"]
    refs = {
        k: {m: w4[w][m]["estimate"] for m in (*METRICS, "fad_clap")}
        for k, w in (("input", "input"), ("A0", "A0_gt"))
    }
    for label, sub in (
        ("base_ctf", "matched_dev_v5_base_ctf"),
        ("v3", "matched_dev_v5_blind_route_v3"),
    ):
        g = json.loads((v5 / sub / "summary.json").read_text())["groups"]["all"]
        refs[label] = {m: g[m] for m in (*METRICS, "fad_clap")}
    return refs


def summarize(measures, targets, out):
    rows = registered_rows()
    ids = [r["sample_id"] for r in rows]
    sources = [r["source_id"] for r in rows]
    arms = list(dict.fromkeys([*REFERENCES, *targets]))
    if len(arms) == 4:
        raise ValueError("Supply at least one candidate")
    common = measures / "protocol.json"
    protocol = json.loads(common.read_text())
    if protocol["dev_manifest_sha256"] != sha256(DEV):
        raise ValueError("Changed Dev manifest")
    with np.load(measures / "clean.npz", allow_pickle=False) as z:
        if list(z["ids"]) != ids:
            raise ValueError("Clean CLAP order differs")
        clean = z["clean"].astype(np.float64)
    arrays = {}
    scores = {}
    per_clip = {}
    inputs = {}
    for arm in arms:
        reg = json.loads((measures / arm / "inputs.json").read_text())
        if reg["common_sha256"] != sha256(common):
            raise ValueError("Mixed scoring protocols")
        per_clip[arm], arrays[arm], scores[arm] = read_scores(
            measures / arm, ids, sources
        )
        folder = measures / arm
        device_file = folder / "devices.json"
        inputs[arm] = dict(
            render=reg["render"],
            csv_sha256=sha256(folder / "per_clip.csv"),
            embeddings_sha256=sha256(folder / "embeddings.npz"),
            devices=json.loads(device_file.read_text())
            if device_file.is_file()
            else dict(waveform="cpu", clap=protocol["device"], audiobox_pq=None),
        )
    pq_devices = {
        v["devices"]["audiobox_pq"]
        for v in inputs.values()
        if v["devices"]["audiobox_pq"] is not None
    }
    if len(pq_devices) > 1:
        raise ValueError("The panel mixes AudioBox execution devices")
    # The historical cache key 'device' identifies the explicitly loaded CLAP model.
    protocol["clap_device"] = protocol.pop("device")
    out.mkdir(parents=True, exist_ok=True)
    result = dict(
        manifest_sha256=sha256(DEV),
        seed=SEED,
        replicates=B,
        unit="source_id",
        scorers=protocol,
        inputs=inputs,
        clean_file_sha256=sha256(measures / "clean.npz"),
        groups={},
        guards={},
    )
    for group in ("all", "reverb", "non_reverb", "clip", "single", "multiple"):
        ix = np.array([i for i, r in enumerate(rows) if selected(r, group)], dtype=int)
        weights, n_src, n_groups = draw_weights(np.array(sources)[ix])
        den = weights.sum(axis=1)
        systems = {}
        values = {}
        metrics = (*METRICS, "reverb_msd") if group == "reverb" else METRICS
        for arm in arms:
            cols = {k: weights @ scores[arm][k][ix] / den for k in metrics}
            if any(not np.isfinite(v).all() for v in cols.values()):
                raise ValueError("Missing subgroup metrics")
            fad = PooledFAD(clean[ix], arrays[arm][ix])
            cols["fad_clap"] = np.array([fad(w) for w in weights])
            if (
                abs(
                    cols["fad_clap"][0]
                    - fad_from_covariance(clean[ix], arrays[arm][ix])
                )
                > 1e-5
            ):
                raise ValueError("Pooled FAD failed covariance cross-check")
            values[arm] = cols
            systems[arm] = {k: float(v[0]) for k, v in cols.items()}
        contrasts = {}
        for arm in targets:
            for ref in ("A0", "base_ctf", "v3"):
                diff = {k: v - values[ref][k] for k, v in values[arm].items()}
                contrasts[arm + "_minus_" + ref] = {
                    k: interval(v, n_src, n_groups, k == "fad_clap")
                    for k, v in diff.items()
                }
        result["groups"][group] = dict(
            clips=len(ix), sources=n_src, systems=systems, paired_contrasts=contrasts
        )
        print(group, len(ix), "clips", n_src, "sources", flush=True)
    for arm in arms:
        entries = {}
        for tag in GUARDS:
            active = np.array([tag in r["degradations"] for r in rows])
            for k in ("input", "A0", arm):
                if not np.array_equal(np.isfinite(scores[k][tag]), active):
                    raise ValueError("Unexpected guard availability: " + k + "/" + tag)
            n = int(active.sum())
            means = (
                {k: float(scores[k][tag][active].mean()) for k in ("input", "A0", arm)}
                if n
                else {}
            )
            eligible = bool(n >= 10 and means.get("input", 0) > 1e-12)
            norm = (means[arm] - means["A0"]) / means["input"] if eligible else None
            entries[tag] = dict(
                n=n,
                mean_errors=means,
                eligible=eligible,
                normalized_vs_A0=norm,
                violated=bool(eligible and norm > 0.05),
            )
        result["guards"][arm] = dict(
            eligible=sum(r["eligible"] for r in entries.values()),
            violations=[tag for tag, e in entries.items() if e["violated"]],
            attributes=entries,
        )
    historic = historical_references()
    result["reference_recheck"] = {
        arm: {m: result["groups"]["all"]["systems"][arm][m] - v for m, v in rec.items()}
        for arm, rec in historic.items()
    }
    with (out / "per_clip.csv").open("w", newline="") as f:
        wr = csv.DictWriter(
            f, fieldnames=["arm", *per_clip[targets[0]][0]], lineterminator="\n"
        )
        wr.writeheader()
        for arm in targets:
            wr.writerows(dict(arm=arm, **r) for r in per_clip[arm])
    with (out / "source_deltas.csv").open("w", newline="") as f:
        wr = csv.writer(f, lineterminator="\n")
        wr.writerow(["source_id", "clips", "arm", "reference", *METRICS])
        for src in sorted(set(sources)):
            ix = np.array(sources) == src
            for arm in targets:
                for ref in ("A0", "base_ctf", "v3"):
                    wr.writerow(
                        [
                            src,
                            int(ix.sum()),
                            arm,
                            ref,
                            *[
                                float((scores[arm][m] - scores[ref][m])[ix].mean())
                                for m in METRICS
                            ],
                        ]
                    )
    atomic_json(out / "summary.json", result)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--measures", type=Path, required=True)
    cli.add_argument("--arms", nargs="+", required=True)
    cli.add_argument("--out", type=Path, required=True)
    args = cli.parse_args()
    with threadpool_limits(1):
        summarize(args.measures, args.arms, args.out)
