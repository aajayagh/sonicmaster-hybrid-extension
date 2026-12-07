"""Pooled CLAP FAD and paired, source-clustered BCa intervals for V36."""

import csv
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy import stats
from threadpoolctl import threadpool_limits

REVERB = {"small", "big", "mix", "real"}
GUARDS = (
    "airy",
    "boom",
    "bright",
    "clarity",
    "clip",
    "comp",
    "dark",
    "mic",
    "mud",
    "punch",
    "stereo",
    "vocal",
    "volume",
    "warm",
    "xband",
)
P = Path("artifacts/v36/blind_prompt/protocol.json")


def bca(point, boots, jack):
    boots = np.asarray(boots)
    boots = boots[np.isfinite(boots)]
    jack = np.asarray(jack)
    jack = jack[np.isfinite(jack)]
    if len(boots) < 2 or len(jack) < 2:
        return {"estimate": float(point), "ci95": None, "valid_draws": len(boots)}
    p = (np.sum(boots < point) + 0.5 * np.sum(boots == point)) / len(boots)
    z0 = stats.norm.ppf(np.clip(p, 0.5 / len(boots), 1 - 0.5 / len(boots)))
    j = jack.mean() - jack
    den = 6 * np.sum(j * j) ** 1.5
    accel = np.sum(j**3) / den if den > 1e-24 else 0.0
    z = z0 + stats.norm.ppf([0.025, 0.975])
    divisor = 1.0 - accel * z
    if np.any(divisor <= 0):
        return {
            "estimate": float(point),
            "ci95": None,
            "valid_draws": len(boots),
            "reason": "BCa pole",
        }
    q = stats.norm.cdf(z0 + z / divisor)
    return {
        "estimate": float(point),
        "ci95": np.quantile(boots, q).tolist(),
        "valid_draws": len(boots),
    }


class PooledFAD:
    def __init__(self, x, y):
        x, y = x.astype(np.float64), y.astype(np.float64)
        self.xx = x @ x.T
        self.xy = x @ y.T
        self.yy = y @ y.T

    def __call__(self, w):
        n = w.sum()
        if n < 2:
            return np.nan
        i = np.flatnonzero(w)
        weights = w[i].astype(np.float64)
        idx = np.ix_(i, i)
        a, b, c = self.xx[idx], self.xy[idx], self.yy[idx]
        p = weights / n
        mx2, my2 = p @ a @ p, p @ c @ p
        row, col = b @ p, p @ b
        mxmy = p @ row
        centered = b - row[:, None] - col[None, :] + mxmy
        root = np.sqrt(weights)
        singular = np.linalg.svd(
            (root[:, None] * centered) * root[None, :], compute_uv=False
        ).sum()
        cov_trace = (
            weights @ (np.diag(a) + np.diag(c)) - n * (mx2 + my2) - 2 * singular
        ) / (n - 1)
        value = float(mx2 + my2 - 2 * mxmy + cov_trace)
        if value < -1e-6:
            raise ValueError("Negative FAD beyond numerical tolerance")
        return max(value, 0.0)


def verify_fad(x, y):
    from scipy.linalg import eigh

    x, y = x.astype(np.float64), y.astype(np.float64)
    weights = np.ones(len(x))
    a, b = np.cov(x, rowvar=False), np.cov(y, rowvar=False)
    eig, v = eigh(a)
    root = (v * np.sqrt(eig.clip(min=0))) @ v.T
    trace = np.sqrt(eigh(root @ b @ root, eigvals_only=True).clip(min=0)).sum()
    reference = (
        np.square(x.mean(0) - y.mean(0)).sum() + np.trace(a) + np.trace(b) - 2 * trace
    )
    difference = abs(reference - PooledFAD(x, y)(weights))
    if difference > 1e-5:
        raise ValueError("CLAP FAD factorization mismatch")
    return float(difference)


def make_weights(rows, B, seed):
    ids = sorted({r["source_id"] for r in rows})
    index = np.array([ids.index(r["source_id"]) for r in rows])
    m = len(ids)
    draws = np.random.default_rng(seed).integers(m, size=(B, m))
    counts = np.stack([np.bincount(draw, minlength=m) for draw in draws])
    jack = np.ones((m, m), dtype=int) - np.eye(m, dtype=int)
    return np.vstack([np.ones(m, dtype=int), counts, jack])[:, index]


def auroc(labels, signals, weights):
    from sklearn.metrics import roc_auc_score

    return np.array(
        [
            roc_auc_score(labels, signals, sample_weight=w)
            if w[labels].sum() and w[~labels].sum()
            else np.nan
            for w in weights
        ]
    )


def audit(rows, systems, scores, baseline):
    result = {}
    counts = {a: 0 for a in systems}
    for attr in GUARDS:
        sids = [
            r["sample_id"]
            for r in rows
            if all(attr in scores[r["sample_id"]][a]["guard_errors"] for a in systems)
        ]
        err = (
            {
                a: float(np.mean([scores[s][a]["guard_errors"][attr] for s in sids]))
                for a in systems
            }
            if sids
            else {}
        )
        eligible = len(sids) >= 10 and err.get("input", 0) > 1e-12
        norm = (
            {a: (err[a] - err[baseline.get(a, a)]) / err["input"] for a in systems}
            if err.get("input", 0) > 1e-12
            else {}
        )
        failed = [a for a in systems if eligible and norm[a] > 0.05]
        for a in failed:
            counts[a] += 1
        result[attr] = {
            "n": len(sids),
            "eligible": eligible,
            "mean_error": err,
            "normalized": norm,
            "failed": failed,
        }
    return {"rules": result, "fail_counts": counts}


def analyze(panel, out, summary_ref=None, score_refs=()):
    if not Path("/kaggle/working").is_dir():
        raise RuntimeError("Run scoring statistics on Kaggle")
    out.mkdir(parents=True, exist_ok=False)
    root = Path("/kaggle/input")
    provenances = []
    for p in root.rglob("score_provenance.json"):
        pr = json.loads(p.read_text())
        if pr["panel"] == panel:
            provenances.append((p, pr))
    if len(provenances) != 2 or {p["part"] for _, p in provenances} != {
        "spectral",
        "perceptual",
    }:
        raise ValueError("Need both fresh scoring passes")
    spec_path, spec_pr = next(x for x in provenances if x[1]["part"] == "spectral")
    pq_path, pq_pr = next(x for x in provenances if x[1]["part"] == "perceptual")
    for field in ("ids", "scoring_frames", "arms", "panel"):
        if spec_pr[field] != pq_pr[field]:
            raise ValueError("Scoring passes disagree on " + field)
    for field in ("inference_backend", "parity_sha256", "inference_receipt_sha256"):
        if spec_pr.get(field) != pq_pr.get(field):
            raise ValueError(
                "Scoring passes used different inference evidence: " + field
            )
    protocol = json.loads(P.read_text())
    B, seed = protocol["bootstrap"]["B"], protocol["bootstrap"]["seed"]
    if B != 2000:
        raise ValueError("Unexpected replicate count")
    score_files = {
        path.name: path.read_bytes()
        for path in (
            spec_path.parent / "spectral.json",
            spec_path.parent / "radar.json",
            pq_path.parent / "pq.json",
        )
    }
    spectral = json.loads(score_files["spectral.json"])
    pq = json.loads(score_files["pq.json"])
    radar = json.loads(score_files["radar.json"])
    systems = spec_pr["arms"]
    ids = spec_pr["ids"]
    if panel == "dev":
        manifest = Path("artifacts/10_extension/v4/matched_dev_recheck/manifest.json")
        contrasts = protocol["contrasts"]
    else:
        (manifest,) = root.rglob("medley/manifest.json")
        contrasts = [[a, "A0"] for a in systems if a in ("v3", "v3_gamma1")]
        if "v3_gamma1" in systems and "v3" in systems:
            contrasts.append(["v3_gamma1", "v3"])
    by_id = {r["sample_id"]: r for r in json.loads(manifest.read_text())}
    if set(by_id) != set(ids) or set(spectral) != set(ids) or set(pq) != set(ids):
        raise ValueError("Scorer coverage differs from manifest")
    rows = [by_id[s] for s in ids]
    file = pq_path.parent / "embeddings.npz"
    with file.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != pq_pr["embeddings_sha256"]:
            raise ValueError("CLAP archive changed")
    with np.load(file, allow_pickle=False) as dump:
        if list(dump["ids"]) != ids:
            raise ValueError("Embedding ID order changed")
        emb = {a: dump[a] for a in ("clean", *systems)}
    all_weights = make_weights(rows, B, seed)
    subsets = {"all": np.ones(len(rows), dtype=bool)}
    rev = np.array([bool(set(r["degradations"]) & REVERB) for r in rows])
    if panel == "dev":
        single = np.array([len(set(r["degradations"])) == 1 for r in rows])
        subsets.update(
            reverb=rev,
            non_reverb=~rev,
            clip=np.array(["clip" in r["degradations"] for r in rows]),
            single=single,
            multiple=~single,
        )
    else:
        for field in ("source_id", "case"):
            for value in sorted({r[field] for r in rows}):
                subsets[field + "/" + value] = np.array(
                    [r[field] == value for r in rows]
                )

    def ci(a):
        return bca(a[0], a[1 : B + 1], a[B + 1 :])

    result = {
        "panel": panel,
        "bootstrap": protocol["bootstrap"],
        "groups": {},
        "provenance": {"spectral": spec_pr, "perceptual": pq_pr},
        "summary_kernel": summary_ref,
        "score_kernels": list(score_refs),
        "manifest_sha256": hashlib.sha256(manifest.read_bytes()).hexdigest(),
        "score_file_sha256": {
            **{
                name: hashlib.sha256(data).hexdigest()
                for name, data in score_files.items()
            },
            "embeddings.npz": pq_pr["embeddings_sha256"],
        },
    }
    result["fad_equivalence_abs"] = verify_fad(emb["clean"], emb["input"])
    draw = all_weights[1]
    expanded = np.repeat(np.arange(len(draw)), draw)
    expanded_score = PooledFAD(emb["clean"][expanded], emb["input"][expanded])(
        np.ones(len(expanded))
    )
    weighted_score = PooledFAD(emb["clean"], emb["input"])(draw)
    result["fad_weighted_vs_expanded_abs"] = abs(expanded_score - weighted_score)
    if result["fad_weighted_vs_expanded_abs"] > 1e-7:
        raise ValueError("Weighted FAD differs from explicitly resampled embeddings")
    with (out / "per_clip.csv").open("x", newline="") as f:
        keys = [
            "sample_id",
            "source_id",
            "arm",
            "frames",
            "ssim",
            "kl1000",
            "pq",
            "reverb_msd",
            "u_loc",
            "u_eff",
        ]
        writer = csv.DictWriter(f, keys)
        writer.writeheader()
        for i, r in enumerate(rows):
            sid = r["sample_id"]
            for a in systems:
                sp = spectral[sid][a]
                rd = radar.get(sid, {}).get(a, {})
                writer.writerow(
                    dict(
                        sample_id=sid,
                        source_id=r["source_id"],
                        arm=a,
                        frames=spec_pr["scoring_frames"][i],
                        ssim=sp["ssim"],
                        kl1000=sp["kl1000"],
                        pq=pq[sid][a],
                        reverb_msd=sp.get("msd"),
                        u_loc=rd.get("u_loc_mean"),
                        u_eff=rd.get("u_eff_mean"),
                    )
                )
    for group, mask in subsets.items():
        sel = [sid for sid, keep in zip(ids, mask) if keep]
        w = all_weights[:, mask]
        den = w.sum(1)
        unique, inv = np.unique(w, axis=0, return_inverse=True)
        block = {
            "clips": len(sel),
            "sources": len({by_id[s]["source_id"] for s in sel}),
            "arms": {},
            "contrasts": {},
        }
        arrays = {}
        for a in systems:
            metrics = {
                "ssim": [spectral[s][a]["ssim"] for s in sel],
                "kl1000": [spectral[s][a]["kl1000"] for s in sel],
                "pq": [pq[s][a] for s in sel],
            }
            if all("u_eff_mean" in radar.get(s, {}).get(a, {}) for s in sel):
                metrics["u_eff"] = [radar[s][a]["u_eff_mean"] for s in sel]
            arm = {
                k: np.divide(
                    w @ np.asarray(v), den, out=np.full(len(den), np.nan), where=den > 0
                )
                for k, v in metrics.items()
            }
            msd = np.array([spectral[s][a].get("msd", np.nan) for s in sel])
            if np.isfinite(msd).any():
                total = w[:, np.isfinite(msd)].sum(1)
                arm["reverb_msd"] = np.divide(
                    w @ np.nan_to_num(msd),
                    total,
                    out=np.full(len(total), np.nan),
                    where=total > 0,
                )
            fad = PooledFAD(emb["clean"][mask], emb[a][mask])
            arm["fad_clap"] = np.array([fad(v) for v in unique])[inv]
            arrays[a] = arm
            block["arms"][a] = {k: ci(v) for k, v in arm.items() if np.isfinite(v[0])}
        for alt, base in contrasts:
            block["contrasts"][alt + "-vs-" + base] = {
                k: ci(v - arrays[base][k])
                for k, v in arrays[alt].items()
                if k in arrays[base] and np.isfinite(v[0])
            }
        if panel == "dev":
            block["guards"] = audit(
                [r for r, keep in zip(rows, mask) if keep],
                systems,
                spectral,
                {
                    "input": "A0_gt",
                    "v3_gt": "A0_gt",
                    "v3_blind": "A0_blind",
                },
            )
        result["groups"][group] = block
        print("Summarized", group, block["clips"], flush=True)
    if panel == "dev":
        result["guards"] = audit(
            rows,
            systems,
            spectral,
            {
                "input": "A0_gt",
                "v3_gt": "A0_gt",
                "A0_blind": "A0_blind",
                "v3_blind": "A0_blind",
            },
        )
        result["guards_common_gt"] = audit(
            rows, systems, spectral, {a: "A0_gt" for a in systems}
        )
        auc = {
            a: auroc(
                rev, np.array([radar[s][a]["u_loc_mean"] for s in ids]), all_weights
            )
            for a in ("v3_gt", "v3_blind")
        }
        result["radar_auc"] = {a: ci(v) for a, v in auc.items()}
        result["radar_auc"]["blind-minus-gt"] = ci(auc["v3_blind"] - auc["v3_gt"])
        primary = result["groups"]["all"]["contrasts"]["v3_blind-vs-v3_gt"]
        reasons = []
        for k, t in (("pq", -0.05), ("ssim", -0.02)):
            if primary[k]["ci95"] is None:
                raise ValueError("Undefined CI for preregistered alert")
            if primary[k]["estimate"] <= t and primary[k]["ci95"][1] < 0:
                reasons.append(k)
        failures = result["guards"]["fail_counts"]
        if failures["v3_blind"] > failures["v3_gt"]:
            reasons.append("guards")
        if auc["v3_gt"][0] - auc["v3_blind"][0] > 0.05:
            reasons.append("radar_auroc")
        result["BLIND_PROMPT_ALERT"] = bool(reasons)
        result["alert_reasons"] = reasons
    result["per_clip_sha256"] = hashlib.sha256(
        (out / "per_clip.csv").read_bytes()
    ).hexdigest()
    (out / "summary.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser()
    p.add_argument("panel", choices=("dev", "medley"))
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--summary-ref")
    p.add_argument("--score-ref", action="append", default=[])
    a = p.parse_args()
    with threadpool_limits(1):
        analyze(a.panel, a.out, a.summary_ref, a.score_ref)
