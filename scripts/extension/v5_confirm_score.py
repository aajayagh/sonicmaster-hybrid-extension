"""Collect private Confirm renders, then score the frozen IDs and paired effects."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache

import numpy as np

from scripts.extension.v5_lock_confirm import OUT, ROOT, lock_json, sha256

REVERB = {"small", "big", "mix", "real"}
ARMS = ("input", "A0", "base_ctf", "blind_route_v3")
ATTRIBUTES = ("airy", "boom", "bright", "clarity", "clip", "comp", "dark", "mic", "mud", "punch",
              "stereo", "vocal", "volume", "warm", "xband")


def matched_manifest():
    import soundfile as sf

    rows = json.loads((OUT / "inputs.json").read_text(encoding="utf-8"))
    frozen = sha256(OUT / "protocol.json")
    files = {}
    for folder in sorted((OUT / "renders").glob("shard_*")):
        run = json.loads((folder / "infer_meta.json").read_text(encoding="utf-8"))
        if run["protocol_sha256"] != frozen:
            raise ValueError(f"Protocol mismatch: {folder}")
        for row in run["results"]:
            sid = row["sample_id"]
            if sid in files or set(row["arms"]) != set(ARMS[2:]):
                raise ValueError(f"Unexpected arm coverage for {sid}")
            files[sid] = folder, row
    if set(files) != {r["sample_id"] for r in rows}:
        raise ValueError(f"Expected all 1960 renders for each arm; got {len(files)} matched IDs")
    for row in rows:
        folder, run_row = files[row["sample_id"]]
        if run_row["source_id"] != row["source_id"]:
            raise ValueError(f"Source mismatch for {row['sample_id']}")
        for arm in ARMS[2:]:
            path = folder / arm / (row["sample_id"] + ".flac")
            info = sf.info(path)
            expected = run_row["arms"][arm]
            if not (sha256(path) == expected["sha256"] and info.frames == expected["frames"] == row["frames"]
                    and info.samplerate == 44100 and info.channels == 2 and info.subtype == "PCM_16"):
                raise ValueError(f"Invalid export: {path}")
            row["paths"][arm] = str(path)
            row["sha256"][arm] = expected["sha256"]
    lock_json(OUT / "manifest.json", rows)


def spectral(rows, workers, *, arms=ARMS, out=OUT):
    from scripts.extension.eval_dev import logmel
    from scripts.extension.v4_rescore_dev import read_audio, save
    from scripts.extension.v4_runtime import spectral_scores
    from scripts.neural_codec_bypass.fallback_attributes import evaluator

    sys.path.insert(0, str(ROOT / "SonicMaster/evaluation"))
    from evaluate_control_multiple_degs_mass import modulation_spectrum_distance

    evaluate = evaluator()

    @lru_cache(maxsize=24)
    def clean_reference(path, frames):
        audio = read_audio(dict(paths={"clean": path}, frames=frames, sample_id="clean"), "clean")
        mono = audio.mean(axis=1)
        return audio, mono, logmel(mono)

    def measure(row):
        clean, cm, ref_mel = clean_reference(row["paths"]["clean"], row["frames"])
        x = read_audio(row, "input")
        xm = x.mean(axis=1)
        degs = set(row["degradations"])
        result = []
        for arm in arms:
            y = x if arm == "input" else read_audio(row, arm)
            ym = y.mean(axis=1)
            ssim, kl = spectral_scores(ref_mel, y.T)
            errors = {}
            for attr, values in evaluate(cm, xm, ym, sorted(degs - REVERB), clean, x, y).items():
                error = values.get("abs_error_after", values.get("cosine_abs_error_after"))
                if error is not None and np.isfinite(error):
                    errors[attr] = float(error)
            msd = float(modulation_spectrum_distance(cm, ym, fs=44100)) if degs & REVERB else None
            result.append(dict(sample_id=row["sample_id"], source_id=row["source_id"], arm=arm,
                               ssim=float(ssim), kl1000=float(kl), msd=msd, errors=errors))
        return result

    values = measure(rows[0])
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for n, result in enumerate(pool.map(measure, rows[1:]), 2):
            values.extend(result)
            if n % 50 == 0:
                print(f"Spectral/guards {n}/{len(rows)}", flush=True)
    save(out / "spectral.json", values)


def fad_from_covariance(x, y):
    # The trace of the covariance product square root equals the nuclear norm of
    # the product of the sample factors, using smaller feature-space matrices here.
    from scipy.linalg import eigh

    xc, yc = x - x.mean(0), y - y.mean(0)
    a, b = (m.T @ m / (len(m) - 1) for m in (xc, yc))
    eigenvalues, vectors = eigh(a, check_finite=False)
    root = (vectors * np.sqrt(np.maximum(eigenvalues, 0))) @ vectors.T
    product = root @ b @ root
    trace_root = np.sqrt(np.maximum(eigh(product, eigvals_only=True, check_finite=False), 0)).sum()
    return float(np.square(x.mean(0) - y.mean(0)).sum() + np.trace(a) + np.trace(b) - 2 * trace_root)


def paired_fad_interval(emb, cluster_indices, draws, *, reuse_precomputed=False):
    sampled = []
    cache_path = OUT / "fad_bootstrap_cache.json"
    key = fad_cache_key(emb) if reuse_precomputed else None
    for i, draw in enumerate(draws, 1):
        if key is not None and (i == 1 or i % 25 == 0) and cache_path.is_file():
            cached = json.loads(cache_path.read_text(encoding="utf-8"))
            if cached.get("key") == key:
                return cached["ci95"]
        ix = np.concatenate([cluster_indices[j] for j in draw])
        clean = emb["clean"][ix]
        sampled.append(fad_from_covariance(clean, emb["blind_route_v3"][ix]) -
                       fad_from_covariance(clean, emb["A0"][ix]))
        if i % 100 == 0:
            print(f"Paired FAD bootstrap {i}/{len(draws)}", flush=True)
    return np.percentile(sampled, [2.5, 97.5]).tolist()


def fad_cache_key(emb):
    return {"protocol_sha256": sha256(OUT / "protocol.json"),
            "embeddings": {arm: hashlib.sha256(np.ascontiguousarray(emb[arm]).tobytes()).hexdigest()
                           for arm in ("clean", "A0", "blind_route_v3")}}


def prepare_fad(rows, baseline_dir):
    from scripts.extension.v4_rescore_dev import save

    ids = [r["sample_id"] for r in rows]
    with (np.load(OUT / baseline_dir / "clap_embeddings.npz", allow_pickle=False) as baseline,
          np.load(OUT / "v5_scores" / "clap_embeddings.npz", allow_pickle=False) as v5):
        if list(baseline["ids"]) != ids or list(v5["ids"]) != ids:
            raise ValueError("CLAP ID order differs from frozen manifest")
        emb = {"clean": baseline["clean"], "A0": baseline["A0"], "blind_route_v3": v5["blind_route_v3"]}
    if any(not np.isfinite(matrix).all() or len(matrix) != len(ids) for matrix in emb.values()):
        raise ValueError("Invalid CLAP coverage")
    config = json.loads((OUT / "protocol.json").read_text(encoding="utf-8"))["bootstrap"]
    source_ids = sorted({row["source_id"] for row in rows})
    blocks = {src: [] for src in source_ids}
    for index, row in enumerate(rows):
        blocks[row["source_id"]].append(index)
    draws = np.random.default_rng(config["seed"]).integers(len(blocks), size=(config["replicates"], len(blocks)))
    interval = paired_fad_interval(emb, list(blocks.values()), draws)
    save(OUT / "fad_bootstrap_cache.json", dict(key=fad_cache_key(emb), ci95=interval))


def summarize(rows):
    from scripts.extension.v4_rescore_dev import save

    protocol = json.loads((OUT / "protocol.json").read_text(encoding="utf-8"))
    ids = [r["sample_id"] for r in rows]
    pq = json.loads((OUT / "pq.json").read_text(encoding="utf-8"))
    with np.load(OUT / "clap_embeddings.npz", allow_pickle=False) as z:
        embeddings = {arm: z[arm] for arm in ("clean", *ARMS)}
        if pq["ids"] != ids or list(z["ids"]) != ids:
            raise ValueError("Scoring ID order differs from frozen manifest")
    scored = json.loads((OUT / "spectral.json").read_text(encoding="utf-8"))
    values = {(r["sample_id"], r["arm"]): r for r in scored}
    if len(scored) != len(values) or set(values) != {(sid, arm) for sid in ids for arm in ARMS}:
        raise ValueError("Missing or duplicated spectral rows")
    for arm in ARMS:
        for sid, score in zip(ids, pq["scores"][arm], strict=True):
            values[sid, arm]["pq"] = score
    selectors = {"all": [], "single": [], "multiple": [], "reverb": [], "non_reverb": [], "clip": []}
    for i, row in enumerate(rows):
        degs = set(row["degradations"])
        selectors["all"].append(i)
        selectors["single" if len(degs) == 1 else "multiple"].append(i)
        selectors["reverb" if degs & REVERB else "non_reverb"].append(i)
        if "clip" in degs:
            selectors["clip"].append(i)
    groups, contrasts = {}, {}
    rng = np.random.default_rng(protocol["bootstrap"]["seed"])
    for group, indices in selectors.items():
        source_ids = sorted({rows[i]["source_id"] for i in indices})
        blocks = {src: [] for src in source_ids}
        for j, i in enumerate(indices):
            blocks[rows[i]["source_id"]].append(j)
        cluster_indices = list(blocks.values())
        draws = rng.integers(len(source_ids), size=(protocol["bootstrap"]["replicates"], len(source_ids)))
        metrics = ("ssim", "kl1000", "pq", "msd") if group == "reverb" else ("ssim", "kl1000", "pq")
        data = {arm: {k: np.array([values[ids[i], arm][k] for i in indices]) for k in metrics} for arm in ARMS}
        emb = {key: array[indices] for key, array in embeddings.items()}
        groups[group] = dict(n_clips=len(indices), n_sources=len(source_ids), systems={
            arm: dict({k: float(v.mean()) for k, v in data[arm].items()}, fad_clap=fad_from_covariance(emb["clean"], emb[arm]))
            for arm in ARMS
        })
        contrasts[group] = {}
        for base in ("A0", "base_ctf"):
            alt = "blind_route_v3"
            result = contrasts[group][f"{alt}_vs_{base}"] = {}
            for k in metrics:
                deltas = data[alt][k] - data[base][k]
                sums = np.array([deltas[ix].sum() for ix in cluster_indices])
                counts = np.array([len(ix) for ix in cluster_indices])
                sampled = sums[draws].sum(axis=1) / counts[draws].sum(axis=1)
                result[k] = dict(delta=float(deltas.mean()), ci95=np.percentile(sampled, [2.5, 97.5]).tolist())
            if group == "all" and base == "A0":
                ci = paired_fad_interval(emb, cluster_indices, draws, reuse_precomputed=True)
                result["fad_clap"] = dict(delta=groups[group]["systems"][alt]["fad_clap"] -
                                          groups[group]["systems"][base]["fad_clap"],
                                          ci95=ci)
    guards = {}
    for attr in ATTRIBUTES:
        matched = [sid for sid in ids if all(attr in values[sid, arm]["errors"] for arm in ARMS)]
        error = {arm: float(np.mean([values[sid, arm]["errors"][attr] for sid in matched]))
                 for arm in ARMS} if matched else {}
        valid = len(matched) >= protocol["guards"]["min_n"] and error.get("input", 0) > 1e-12
        delta = {arm: (error[arm] - error["A0"]) / error["input"] for arm in ARMS[2:]} if valid else {}
        guards[attr] = dict(n=len(matched), errors=error, normalized_vs_A0=delta, eligible=valid,
                            violations=[arm for arm, d in delta.items() if d > protocol["guards"]["max_normalized_delta"]])
    save(OUT / "guard_audit.json", guards)
    save(OUT / "bootstrap_ci.json", contrasts)
    save(OUT / "summary.json", dict(groups=groups, embedding_dim=int(embeddings["clean"].shape[1]),
                                    embeddings_per_arm={arm: len(array) for arm, array in embeddings.items()}))
    with (OUT / "per_clip.csv").open("w", newline="", encoding="utf-8") as stream:
        fields = ("sample_id", "source_id", "arm", "ssim", "kl1000", "msd", "pq")
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(scored)


def merge_perceptual(rows, *, baseline_dir="baseline_scores"):
    """Combine baseline and V5 score caches from the same ordered Confirm IDs."""
    from scripts.extension.v4_rescore_dev import save

    ids = [r["sample_id"] for r in rows]
    pq, embeddings = {}, {}
    for name, arms in ((baseline_dir, ("input", "A0")), ("v5_scores", ARMS[2:])):
        folder = OUT / name
        group = json.loads((folder / "pq.json").read_text(encoding="utf-8"))
        if group["ids"] != ids or set(group["scores"]) != set(arms):
            raise ValueError(f"Unexpected PQ coverage for {name}")
        with np.load(folder / "clap_embeddings.npz", allow_pickle=False) as cache:
            expected = ("clean", *arms) if name == baseline_dir else arms
            if list(cache["ids"]) != ids or set(cache.files) != {"ids", *expected}:
                raise ValueError(f"Unexpected CLAP coverage for {name}")
            for arm in expected:
                matrix = cache[arm]
                if matrix.ndim != 2 or len(matrix) != len(ids) or not np.isfinite(matrix).all():
                    raise ValueError(f"Invalid CLAP matrix for {arm}")
                embeddings[arm] = matrix
        for arm in arms:
            scores = group["scores"][arm]
            if len(scores) != len(ids) or not np.isfinite(scores).all():
                raise ValueError(f"Invalid PQ scores for {arm}")
            pq[arm] = scores
    if len({a.shape[1] for a in embeddings.values()}) != 1:
        raise ValueError("Different embedding dimensions between scorer caches")
    save(OUT / "pq.json", dict(ids=ids, scores=pq))
    with (OUT / "clap_embeddings.npz.part").open("wb") as stream:
        np.savez(stream, ids=np.array(ids), **embeddings)
    (OUT / "clap_embeddings.npz.part").replace(OUT / "clap_embeddings.npz")


def merge_spectral(rows):
    from scripts.extension.v4_rescore_dev import save

    ids = {r["sample_id"] for r in rows}
    scores = []
    for name, arms in (("baseline_scores", ARMS[:2]), ("v5_scores", ARMS[2:])):
        values = json.loads((OUT / name / "spectral.json").read_text(encoding="utf-8"))
        expected = {(sid, arm) for sid in ids for arm in arms}
        if len(values) != len(expected) or {(r["sample_id"], r["arm"]) for r in values} != expected:
            raise ValueError(f"Unexpected spectral coverage for {name}")
        scores.extend(values)
    save(OUT / "spectral.json", scores)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("match", "spectral", "prepare-fad", "merge-perceptual", "merge-spectral", "summarize"))
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--score-arms", choices=("all", "baseline", "v5"), default="all")
    parser.add_argument("--perceptual-baseline-dir", choices=("baseline_scores", "gpu_baseline_scores"),
                        default="baseline_scores")
    args = parser.parse_args()
    if args.step == "match":
        matched_manifest()
    else:
        filename = "inputs.json" if args.step == "spectral" and args.score_arms == "baseline" else "manifest.json"
        rows = json.loads((OUT / filename).read_text(encoding="utf-8"))
        if args.step == "spectral":
            arms, out = {"all": (ARMS, OUT), "baseline": (ARMS[:2], OUT / "baseline_scores"),
                         "v5": (ARMS[2:], OUT / "v5_scores")}[args.score_arms]
            out.mkdir(exist_ok=True)
            spectral(rows, args.workers, arms=arms, out=out)
        elif args.step == "merge-perceptual":
            merge_perceptual(rows, baseline_dir=args.perceptual_baseline_dir)
        elif args.step == "prepare-fad":
            prepare_fad(rows, args.perceptual_baseline_dir)
        elif args.step == "merge-spectral":
            merge_spectral(rows)
        else:
            summarize(rows)
