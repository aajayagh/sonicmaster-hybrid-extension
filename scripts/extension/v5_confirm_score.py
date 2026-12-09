"""Collect private Confirm renders, then score the frozen IDs and paired effects."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path
from tempfile import NamedTemporaryFile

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
    """Paired source bootstrap with delete-one acceleration, keeping the legacy receipt."""
    from scipy.stats import t
    from scripts.v36.summarize_scores import bca

    clusters = [np.asarray(ix, dtype=np.intp) for ix in cluster_indices]
    n = len(clusters)
    full = np.arange(len(emb["clean"]))
    if n < 3 or not np.array_equal(np.sort(np.concatenate(clusters)), full):
        raise ValueError("Invalid source partition")
    if draws.ndim != 2 or draws.shape[1] != n or len(draws) < 2 or draws.min() < 0 or draws.max() >= n:
        raise ValueError("Invalid paired source draws")
    offsets = np.cumsum([len(ix) for ix in clusters], dtype="<i8")
    key = dict(fad_cache_key(emb), method="source-bca-v1",
               draws_sha256=hashlib.sha256(np.asarray(draws, dtype="<i8").tobytes()).hexdigest(),
               clusters_sha256=hashlib.sha256(offsets.tobytes() + np.concatenate(clusters).astype("<i8").tobytes()).hexdigest())
    cache = OUT / "fad_bootstrap_cache_bca.json"
    if reuse_precomputed and cache.is_file():
        cached = json.loads(cache.read_text())
        if cached.get("key") == key:
            return cached["result"]

    def delta(indices):
        clean = emb["clean"][indices]
        return (fad_from_covariance(clean, emb["blind_route_v3"][indices])
                - fad_from_covariance(clean, emb["A0"][indices]))

    point = delta(full)
    boots = np.empty(len(draws))
    for i, draw in enumerate(draws):
        boots[i] = delta(np.concatenate([clusters[j] for j in draw]))
        if (i + 1) % 100 == 0:
            print(f"Paired source bootstrap {i + 1}/{len(draws)}", flush=True)
    jack = np.array([delta(np.setdiff1d(full, ix, assume_unique=True)) for ix in clusters])
    if not np.isfinite(boots).all() or not np.isfinite(jack).all() or not np.isfinite(point):
        raise ValueError("Non-finite FAD replicate")
    corrected = bca(point, boots, jack)
    ci = corrected["ci95"]
    ordered = np.sort(boots)
    result = dict(delta=point, ci95=ci, method="paired source BCa", draws=len(draws), sources=n,
                  bootstrap_range=[float(ordered[0]), float(ordered[-1])],
                  draws_below_point=int(np.sum(boots < point)),
                  percentile_ci95=np.quantile(boots, [0.025, 0.975]).tolist(), bca_ci95=ci)
    # Two order statistics must support each tail. A clipped BCa endpoint at the
    # simulation boundary is otherwise reported as if its tail had been observed.
    if ci is None or ci[0] < ordered[1] or ci[1] > ordered[-2]:
        groups = 20 if n % 20 == 0 else n
        perm = np.random.default_rng(20261119).permutation(n)
        blocked = np.array([delta(np.setdiff1d(full, np.concatenate([clusters[k] for k in block])))
                            for block in np.split(perm, groups)])
        pseudo = groups * point - (groups - 1) * blocked
        center = float(pseudo.mean())
        half_width = t.ppf(0.975, groups - 1) * pseudo.std(ddof=1) / np.sqrt(groups)
        result.update(method="paired delete-group jackknife t", ci95=[center-half_width, center+half_width],
                      jackknife_estimate=center, deleted_sources_per_group=n // groups,
                      jackknife_groups=groups, group_seed=20261119,
                      fallback_reason="BCa pole or endpoint outside supported empirical tails")
    if reuse_precomputed:
        with NamedTemporaryFile("w", dir=cache.parent, delete=False) as tmp:
            json.dump(dict(key=key, result=result), tmp, indent=2, allow_nan=False)
        Path(tmp.name).replace(cache)
    return result


def fad_cache_key(emb):
    return {"protocol_sha256": sha256(OUT / "protocol.json"),
            "embeddings": {arm: hashlib.sha256(np.ascontiguousarray(emb[arm]).tobytes()).hexdigest()
                           for arm in ("clean", "A0", "blind_route_v3")}}


def prepare_fad(rows, baseline_dir, *, merged=None, locked=False, replay=None):
    ids = [r["sample_id"] for r in rows]
    names = ("clean", "A0", "blind_route_v3")
    caches = [(merged, names)] if merged else [
        (OUT / baseline_dir / "clap_embeddings.npz", names[:2]),
        (OUT / "v5_scores" / "clap_embeddings.npz", names[2:])]
    receipts = {}
    if replay is not None:
        caches = [(replay / (arm + ".npz"), (arm,)) for arm in names]
        receipts = {arm: json.loads((replay / (arm + ".json")).read_text()) for arm in names}
    emb = {}
    for path, arms in caches:
        with np.load(path, allow_pickle=False) as bundle:
            if list(bundle["ids"]) != ids:
                raise ValueError(f"CLAP ID order differs from frozen manifest: {path}")
            emb.update({arm: bundle[arm] for arm in arms})
    protocol = json.loads((OUT / "protocol.json").read_text())
    shape = (len(ids), 512)
    if any(matrix.shape != shape or not np.isfinite(matrix).all() for matrix in emb.values()):
        raise ValueError("Invalid CLAP shape or coverage")
    if locked:
        archive = json.loads((OUT / "fad_bootstrap_cache.json").read_text())
        # Git normalizes this tracked Windows JSON to LF. Accept only the two
        # byte encodings of the same line endings, preserving every other byte.
        protocol_bytes = (OUT / "protocol.json").read_bytes().replace(b"\r\n", b"\n")
        hashes = {hashlib.sha256(data).hexdigest() for data in
                  (protocol_bytes, protocol_bytes.replace(b"\n", b"\r\n"))}
        key = fad_cache_key(emb)
        if archive["key"]["protocol_sha256"] not in hashes:
            raise ValueError("Frozen Confirm protocol differs")
        if replay is None and key["embeddings"] != archive["key"]["embeddings"]:
            raise ValueError("Embedding SHA-256 differs from historical FAD cache")
        if replay is not None:
            weights = {name: protocol["scorers_sha256"]["tmp/rescore_failure_segments/" + name]
                       for name in ("630k-audioset-best.pt", "roberta_config.json")}
            for arm, receipt in receipts.items():
                if (receipt["arm"] != arm or receipt["weights"] != weights
                        or receipt["array_sha256"] != key["embeddings"][arm]
                        or receipt["protocol_sha256"] != key["protocol_sha256"]
                        or not receipt["ordered_inputs_sha256"]):
                    raise ValueError("Unregistered re-extraction input for " + arm)

    config = protocol["bootstrap"]
    blocks = {src: [] for src in sorted({row["source_id"] for row in rows})}
    for i, row in enumerate(rows):
        blocks[row["source_id"]].append(i)
    draws = np.random.default_rng(config["seed"]).integers(len(blocks), size=(config["replicates"], len(blocks)))
    result = paired_fad_interval(emb, list(blocks.values()), draws, reuse_precomputed=True)
    if locked:
        old = json.loads((OUT / "bootstrap_ci.json").read_text())["all"]["blind_route_v3_vs_A0"]["fad_clap"]
        systems = json.loads((OUT / "summary.json").read_text())["groups"]["all"]["systems"]
        actual = {arm: fad_from_covariance(emb["clean"], emb[arm]) for arm in names[1:]}
        errors = {arm: actual[arm] - systems[arm]["fad_clap"] for arm in actual}
        replay_error = max(abs(v) for v in [*errors.values(), old["delta"] - result["delta"],
                                            *np.subtract(old["ci95"], result["percentile_ci95"])])
        if replay_error > 1e-5 and replay is None:
            raise ValueError("Historical FAD or percentile interval failed replay")
        filename = "w2_confirm.json" if replay is None else "w2_confirm_replay.json"
        dest = OUT.parent / "plan_followup" / filename
        record = dict(contrast="blind_route_v3 minus A0", clips=len(ids), seed=config["seed"],
                      original=old, revised=result, hashes=fad_cache_key(emb),
                      archive_protocol_sha256=archive["key"]["protocol_sha256"], arm_fad=actual,
                      arm_fad_delta_from_archive=errors, original_matrix_hashes=archive["key"]["embeddings"],
                      exact_arrays=(fad_cache_key(emb)["embeddings"] == archive["key"]["embeddings"]),
                      historical_metrics_reproduced=bool(replay_error <= 1e-5), tolerance=1e-5,
                      max_abs_replay_error=replay_error, extraction=receipts)
        dest.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile("w", dir=dest.parent, delete=False) as tmp:
            json.dump(record, tmp, indent=2, allow_nan=False)
            tmp.write("\n")
        Path(tmp.name).replace(dest)
    return result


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
                result["fad_clap"] = paired_fad_interval(emb, cluster_indices, draws, reuse_precomputed=True)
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
    parser.add_argument("step", choices=("match", "spectral", "prepare-fad", "w2", "merge-perceptual", "merge-spectral", "summarize"))
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--score-arms", choices=("all", "baseline", "v5"), default="all")
    parser.add_argument("--perceptual-baseline-dir", choices=("baseline_scores", "gpu_baseline_scores"),
                        default="baseline_scores")
    parser.add_argument("--clap-cache", type=Path, help="Merged Confirm CLAP archive for W2")
    parser.add_argument("--replay-dir", type=Path, help="Three audited, freshly extracted W2 arms")
    args = parser.parse_args()
    if args.replay_dir and args.clap_cache:
        parser.error("Choose historical merged cache or audited re-extraction")
    if args.step == "match":
        matched_manifest()
    elif args.step == "w2":
        selection = json.loads((OUT / "protocol.json").read_text())["selection"]
        prepare_fad(selection, args.perceptual_baseline_dir, merged=args.clap_cache, locked=True, replay=args.replay_dir)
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
