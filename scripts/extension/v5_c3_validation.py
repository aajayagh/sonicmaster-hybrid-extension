"""Recover full-length C2 validation audio, score all C3 arms and apply the plan."""
from __future__ import annotations

import hashlib
import io
import json
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from scripts.extension.v5_c3_jobs import A0_SHA, CROP_SHA, ROOT, SPLIT_SHA, VAL, VAL_SHA, clean_split, sha

FRAMES = 1320960
WORK = Path("/kaggle/working")
FIXED, LEARNED, OVERRIDE = "c4_gamma1_fixed", "c4_v3_learned", "c4_v3_learned_gamma1"
CANDIDATES = (FIXED, LEARNED, OVERRIDE)
ARMS = ("input", "A0", "base_ctf", *CANDIDATES)
ATTR_SHA = "c4169ce758915dd99847fa62eabb4cdcac7caff309d4d91d228f7c2b72e0a456"


def write_json(path, value):
    tmp = path.with_suffix(".partial")
    tmp.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def validation_rows():
    _, sources = clean_split()
    manifests = json.loads((ROOT / VAL / "c3b_registered.json").read_text())
    val, teacher = (manifests[name] for name in ("val_manifest.csv", "gt_a0_manifest.csv"))
    if teacher["registry_sha256"] != A0_SHA or val["registry_sha256"] != VAL_SHA:
        raise ValueError("Unexpected C3b val/A0 manifests")
    registered = {row["sample_id"]: row for row in teacher["rows"]}
    selected = val["rows"]
    expected = {(src, f"{src}_deg{i}") for src in sources for i in range(1, 8)}
    if Counter((r["source_id"], r["sample_id"]) for r in selected) != Counter(expected):
        raise ValueError("Invalid C3b validation roster")
    rows = []
    for row in selected:
        sid = row["sample_id"]
        a0 = registered[sid]
        if (row["split"], row["prompt"], row["source_id"], row["shard"], a0["frames"]) != (
            "val", a0["prompt"], a0["source_id"], a0["shard"], str(FRAMES)
        ):
            raise ValueError(f"Unexpected A0 provenance for {sid}")
        rows.append({
            "sample_id": sid, "source_id": row["source_id"], "frames": FRAMES,
            "degradations": row["degradations_specifics"].split(";"),
            "input_sha256": a0["input_sha256"], "a0_sha256": a0["sha256"], "a0_path": a0["path"],
        })
    return sorted(rows, key=lambda r: r["sample_id"])


def prepare():
    import soundfile as sf
    from scripts.v36.val_catalog import sidecar
    from scripts.v36.val_manifest import REV
    from scripts.v36.val_parquet_stage import RangeUnavailable, read_selected

    rows = validation_rows()
    locations = json.loads((ROOT / VAL / "locations.json").read_text())
    clean = json.loads((ROOT / VAL / "clean_targets_80.json").read_text())
    if locations["dataset_revision"] != REV:
        raise ValueError("Unexpected official Parquet revision")
    groups = defaultdict(list)
    for row in rows:
        groups[locations["rows"][row["sample_id"]]["parquet"]].append(row)
    out = WORK / "c3b_references"
    out.mkdir()

    def read_with_backoff(part, wanted, signal):
        for attempt in range(6):
            try:
                return read_selected(part, wanted, signal=signal).to_pylist()
            except RangeUnavailable:
                if attempt == 5:
                    raise
                delay = 30 * (attempt + 1)
                print(f"Parquet {part}/{signal}: retry in {delay}s", flush=True)
                time.sleep(delay)

    def recover(group):
        part, items = group
        info, ids, digest = sidecar(int(Path(part).stem))
        index = {row["sample_id"]: row for row in items}
        for sid, row in index.items():
            address = locations["rows"][sid]
            ordinal = address["ordinal"]
            metadata = info[ordinal]["meta"]
            if (digest, ids[ordinal], str(metadata["source_id"]), metadata["split"]) != (
                address["sidecar_sha256"], sid, row["source_id"], "val"
            ):
                raise ValueError(f"Unexpected official validation row: {sid}")
        outputs = {}
        for signal in ("input", "gt"):
            wanted = index if signal == "input" else {sid: r for sid, r in index.items() if sid.endswith("_deg1")}
            if not wanted:
                continue
            table = read_with_backoff(part, wanted, signal)
            if Counter(r["id"] for r in table) != Counter(wanted.keys()):
                raise ValueError(f"Incomplete official Parquet selection: {part}/{signal}")
            for item in table:
                sid = item["id"]
                row = wanted[sid]
                cell = item[signal + "_flac"]
                data = cell["bytes"] if isinstance(cell, dict) else cell
                digest = hashlib.sha256(data).hexdigest()
                expected = row["input_sha256"] if signal == "input" else clean[row["source_id"]]["sha256"]
                if digest != expected:
                    raise ValueError(f"Official audio differs from C2/C1 registry: {sid}/{signal}")
                with sf.SoundFile(io.BytesIO(data)) as audio:
                    if (audio.frames, audio.samplerate, audio.channels) != (1323000, 44100, 2):
                        raise ValueError(f"Unexpected validation audio extent: {sid}")
                path = f"{sid}_input.flac" if signal == "input" else f"{row['source_id']}_clean.flac"
                (out / path).write_bytes(data)
                outputs[path] = digest
        return outputs

    files = {}
    with ThreadPoolExecutor(max_workers=2) as pool:
        for i, outputs in enumerate(pool.map(recover, sorted(groups.items())), 1):
            files.update(outputs)
            if i % 10 == 0 or i == len(groups):
                print(f"Validation references: {i}/{len(groups)} Parquet files, {len(files)}/640 FLACs", flush=True)
    if len(files) != 640:
        raise ValueError("C3b references incomplete")
    write_json(out / "c3b_references.json", {"split_sha256": SPLIT_SHA, "files": files, "rows": 560})


def select_candidate(scores, failures):
    a0 = scores["A0"]
    gates = {
        arm: {
            "guards": not failures[arm],
            "kl": scores[arm]["kl1000"] <= 1.05 * a0["kl1000"],
            "ssim": scores[arm]["ssim"] >= a0["ssim"] + 0.12,
        }
        for arm in CANDIDATES
    }
    passing = [arm for arm in CANDIDATES if all(gates[arm].values())]
    if len(passing) <= 1:
        return next(iter(passing), None), gates
    fixed, learned, override = (scores[arm] for arm in CANDIDATES)
    if FIXED in passing and fixed["pq"] >= override["pq"] - 0.01 and fixed["fad_clap"] <= override["fad_clap"] + 0.005:
        return FIXED, gates
    if LEARNED not in passing:
        return OVERRIDE, gates
    if OVERRIDE in passing and override["pq"] > learned["pq"] and override["fad_clap"] <= learned["fad_clap"]:
        return OVERRIDE, gates
    return LEARNED, gates


def evaluation_inputs():
    from scripts.v36 import scorer_assets

    (receipt,) = Path("/kaggle/input").rglob("c3b_references.json")
    references = json.loads(receipt.read_text())
    if (references["split_sha256"], references["rows"], len(references["files"])) != (SPLIT_SHA, 560, 640):
        raise ValueError("Invalid C3b reference receipt")
    audio = receipt.parent
    for path, digest in references["files"].items():
        if sha(audio / path) != digest:
            raise ValueError(f"Validation reference hash differs: {path}")
    (asset_manifest,) = Path("/kaggle/input").rglob("v36_scorers.json")
    for name, (_, digest, _) in scorer_assets.LOCK.items():
        if sha(asset_manifest.parent / name) != digest:
            raise ValueError(f"Scorer weight hash differs: {name}")
    mounted_a0 = [path for path in Path("/kaggle/input").rglob("a0_manifest.csv") if sha(path) == A0_SHA]
    (a0_manifest,) = mounted_a0
    if sha(a0_manifest) != A0_SHA:
        raise ValueError("Unexpected mounted A0 validation manifest")
    return audio, a0_manifest.parent, asset_manifest.parent, sha(receipt)


def configure_scorers():
    from scripts.v36 import inference as inf, score_worker

    name = "evaluation/evaluate_control_multiple_degs_mass.py"
    inf.fetch(f"https://raw.githubusercontent.com/AMAAI-Lab/SonicMaster/{inf.TEACHER}/{name}",
              ROOT / "SonicMaster" / name, ATTR_SHA)
    score_worker.configure("spectral")
    score_worker.configure("perceptual")


def score():
    rows = validation_rows()
    audio, teacher_root, weights, receipt_sha = evaluation_inputs()
    configure_scorers()
    datasets, models = render(rows, audio, teacher_root)
    measure(rows, datasets, models, weights, receipt_sha)


def baseline_inputs(rows, audio, teacher_root):
    listing = []
    for row in rows:
        sid, src = row["sample_id"], row["source_id"]
        x_path = audio / f"{sid}_input.flac"
        clean = audio / f"{src}_clean.flac"
        teacher = teacher_root / row["a0_path"]
        if sha(x_path) != row["input_sha256"] or sha(teacher) != row["a0_sha256"]:
            raise ValueError(f"Validation waveform hash differs: {sid}")
        listing.append((row, FRAMES, x_path, clean, {"input": x_path, "A0": teacher}))
    return listing


def baseline_provenance(receipt_sha):
    from importlib.metadata import version

    libraries = ("torch", "torchaudio", "numpy", "scipy", "librosa", "scikit-image", "laion-clap")
    # CPU and GPU Kaggle images may suffix identical package versions with different build tags.
    return {
        "split_sha256": SPLIT_SHA, "references_sha256": receipt_sha, "a0_manifest_sha256": A0_SHA,
        "attribute_sha256": ATTR_SHA, "frames": FRAMES,
        "versions": {name: version(name).split("+")[0] for name in libraries},
    }


def embed(listing, weights_directory, arms, *, include_clean=False):
    import torch
    from scripts.extension import v4_rescore_perceptual
    from scripts.extension.v4_clap import matched_embeddings

    v4_rescore_perceptual.CHECKPOINTS = weights_directory
    clap = v4_rescore_perceptual.load_clap(torch, "cpu")
    results = {}
    with torch.inference_mode():
        if include_clean:
            paths = list(dict.fromkeys(item[3] for item in listing))
            clean_vectors = matched_embeddings(clap, paths, [FRAMES] * len(paths))
            index = {path: i for i, path in enumerate(paths)}
            results["clean"] = clean_vectors[[index[item[3]] for item in listing]]
        for arm in arms:
            results[arm] = matched_embeddings(clap, [item[4][arm] for item in listing], [FRAMES] * len(listing))
            print(f"C3b CLAP: {arm}", flush=True)
    return results


def prepare_baseline():
    import numpy as np
    import torch
    from scripts.extension import a1_followup_score

    rows = validation_rows()
    audio, teacher, weights, receipt_sha = evaluation_inputs()
    configure_scorers()
    torch.set_num_threads(3)
    listing = baseline_inputs(rows, audio, teacher)
    out = WORK / "c3b_baseline"
    out.mkdir()
    a1_followup_score.spectrum(listing, out)
    vectors = embed(listing, weights, ("input", "A0"), include_clean=True)
    if any(v.shape != (560, 512) or not np.isfinite(v).all() for v in vectors.values()):
        raise ValueError("Invalid baseline embeddings")
    np.savez_compressed(out / "embeddings.npz", ids=[row["sample_id"] for row in rows], **vectors)
    write_json(out / "baseline_receipt.json", {
        "protocol": baseline_provenance(receipt_sha),
        "spectral_sha256": sha(out / "spectral.json"), "embeddings_sha256": sha(out / "embeddings.npz"),
    })


def render(rows, audio, teacher_root):
    import torch
    from scripts.extension.v4_alignment import align_teacher_to_input
    from scripts.extension.v5_core import V5BaseCTFNet, V5BlindRouteNet
    from scripts.v36.inference import array, write_audio

    input_root = Path("/kaggle/input")
    (radar_path,) = input_root.rglob("clean_radar.json")
    radar = json.loads(radar_path.read_text())
    radar_receipt = json.loads(radar_path.with_name("radar_training_receipt.json").read_text())
    if (radar_receipt["split_sha256"], radar_receipt["crop_manifest_sha256"],
        radar_receipt["checkpoint_sha256"], sha(radar_path.with_name("standalone_u.pt"))) != (
            SPLIT_SHA, CROP_SHA, radar["checkpoint_sha256"], radar["checkpoint_sha256"]
    ):
        raise ValueError("Invalid mounted C3 radar hash")
    models, record = {}, {}
    for arm, key in (("base_ctf", "base"), (FIXED, "fixed"), (LEARNED, "learned")):
        (receipt,) = input_root.rglob(f"{key}_training_receipt.json")
        meta = json.loads(receipt.read_text())
        checkpoint = receipt.with_name("best.pt")
        if (meta["split_sha256"], meta["crop_manifest_sha256"], meta["checkpoint_sha256"]) != (
            SPLIT_SHA, CROP_SHA, sha(checkpoint)
        ):
            raise ValueError(f"Unexpected clean checkpoint for {arm}")
        ckpt = torch.load(checkpoint, map_location="cpu", weights_only=True)
        cfg = ckpt["inference_config"]
        common = {"hop": cfg["hop"], "gate_bias_init": cfg["gate_bias_init"]}
        if arm == "base_ctf":
            model = V5BaseCTFNet(**common)
        else:
            if cfg["fixed_gamma_one"] != (arm == FIXED) or any(
                cfg[name] != radar[name] for name in ("u_deadzone_lo", "u_deadzone_hi")
            ):
                raise ValueError(f"Unexpected C3 model configuration for {arm}")
            history = json.loads(receipt.with_name("history.json").read_text())
            if history["u_ckpt_sha256"] != radar["checkpoint_sha256"]:
                raise ValueError(f"Unexpected radar used by {arm}")
            model = V5BlindRouteNet(**common, fixed_gamma_one=cfg["fixed_gamma_one"],
                                    u_deadzone_lo=cfg["u_deadzone_lo"], u_deadzone_hi=cfg["u_deadzone_hi"])
        model.load_state_dict(ckpt["model"], strict=True)
        models[arm] = model.cuda().eval()
        record[arm] = {**meta, "epoch": ckpt["epoch"], "inference_config": cfg}
    record[OVERRIDE] = {**record[LEARNED], "infer_gamma_override": 1.0}
    rendered = Path("/kaggle/temp/c3b-renders")
    for arm in ARMS[2:]:
        (rendered / arm).mkdir(parents=True)
    listing = []
    with torch.inference_mode():
        for i, row in enumerate(rows, 1):
            sid, src = row["sample_id"], row["source_id"]
            x_path = audio / f"{sid}_input.flac"
            c_path = audio / f"{src}_clean.flac"
            s_path = teacher_root / row["a0_path"]
            if sha(x_path) != row["input_sha256"] or sha(s_path) != row["a0_sha256"]:
                raise ValueError(f"Validation waveform hash differs: {sid}")
            x = array(x_path, FRAMES).T.copy()
            s = array(s_path, FRAMES).T.copy()
            s_t = torch.from_numpy(align_teacher_to_input(x, s, max_lag=512).copy())[None].cuda()
            x_t = torch.from_numpy(x)[None].cuda()
            paths = {"input": x_path, "A0": s_path}
            for arm in ARMS[2:]:
                model = models[LEARNED if arm == OVERRIDE else arm]
                model.infer_gamma_override = 1.0 if arm == OVERRIDE else None
                y, _ = model.forward_track(x_t, s_t)
                if arm == "base_ctf":
                    rms_s = torch.sqrt(s_t.square().mean() + 1e-12)
                    rms_y = torch.sqrt(y.square().mean() + 1e-12)
                    if rms_s > 1e-6 and rms_y > 1e-6:
                        y = y * rms_s / rms_y
                out = rendered / arm / f"{sid}.flac"
                info = write_audio(out, y[0].T.cpu().numpy())
                if info["frames"] != FRAMES:
                    raise ValueError(f"Invalid rendered extent: {arm}/{sid}")
                paths[arm] = out
            listing.append((row, FRAMES, x_path, c_path, paths))
            if i % 40 == 0:
                print(f"C3b renders: {i}/560", flush=True)
    return listing, record


def measure(rows, listing, models, weights_directory, receipt_sha):
    import numpy as np
    import torch
    from threadpoolctl import threadpool_limits
    from scripts.extension import a1_followup_score, v4_rescore_perceptual
    from scripts.extension.v5_plan_dev_stats import PooledFAD, draw_weights, interval
    from scripts.v36.summarize_scores import GUARDS, REVERB

    out = WORK / "c3b"
    out.mkdir()
    torch.set_num_threads(3)
    v4_rescore_perceptual.CHECKPOINTS = weights_directory
    ids = [row["sample_id"] for row in rows]
    embeddings = {}
    baseline = {}
    baseline_receipts = list(Path("/kaggle/input").rglob("baseline_receipt.json"))
    if len(baseline_receipts) > 1:
        raise ValueError("Multiple C3b baseline receipts")
    if baseline_receipts:
        path = baseline_receipts[0]
        record = json.loads(path.read_text())
        if record["protocol"] == baseline_provenance(receipt_sha):
            spectral_file = path.with_name("spectral.json")
            embeddings_file = path.with_name("embeddings.npz")
            if (sha(spectral_file), sha(embeddings_file)) != (record["spectral_sha256"], record["embeddings_sha256"]):
                raise ValueError("C3b baseline output hash mismatch")
            baseline = json.loads(spectral_file.read_text())
            if set(baseline) != set(ids) or any(set(d) != {"input", "A0"} for d in baseline.values()):
                raise ValueError("C3b baseline spectral roster mismatch")
            with np.load(embeddings_file, allow_pickle=False) as saved:
                if list(saved["ids"]) != ids:
                    raise ValueError("C3b baseline embedding order mismatch")
                embeddings = {name: saved[name] for name in ("clean", "input", "A0")}
        else:
            print("Recomputing baseline metrics on the matching scorer versions", flush=True)
    to_measure = [(*item[:4], {k: v for k, v in item[4].items() if k not in ("input", "A0")})
                  for item in listing] if baseline else listing
    a1_followup_score.spectrum(to_measure, out)
    spectral = json.loads((out / "spectral.json").read_text())
    if baseline:
        spectral = {sid: {**baseline[sid], **spectral[sid]} for sid in ids}
        write_json(out / "spectral.json", spectral)
    pq_rows = [
        {**row, "paths": {k: str(v) for k, v in paths.items()}, "sha256": {k: sha(v) for k, v in paths.items()}}
        for row, _, _, _, paths in listing
    ]
    v4_rescore_perceptual.score_pq(pq_rows, ids, torch, out=out, arms=ARMS)
    pq = json.loads((out / "pq.json").read_text())["scores"]
    embeddings.update(embed(listing, weights_directory, [arm for arm in ARMS if arm not in embeddings],
                            include_clean="clean" not in embeddings))
    if any(values.shape != (560, 512) or not np.isfinite(values).all() for values in embeddings.values()):
        raise ValueError("Invalid validation embeddings")
    np.savez_compressed(out / "embeddings.npz", ids=ids, **embeddings)
    result = {"split_sha256": SPLIT_SHA, "validation_manifest_sha256": VAL_SHA, "a0_manifest_sha256": A0_SHA,
              "checkpoints": models, "groups": {}, "guards": {}, "baseline_cache_reused": bool(baseline)}
    reverb = np.array([bool(set(row["degradations"]) & REVERB) for row in rows])
    fields = {"ssim": "ssim", "kl1000": "kl1000", "reverb_msd": "msd"}
    with threadpool_limits(1):
        for group, indices in (("all", np.arange(len(rows))), ("reverb", np.flatnonzero(reverb))):
            weights, n_sources, groups = draw_weights([rows[i]["source_id"] for i in indices])
            totals = weights.sum(axis=1)
            metrics = {}
            for arm in ARMS:
                samples = {"pq": np.asarray(pq[arm])[indices]}
                samples.update({
                    field: np.array([spectral[ids[i]][arm][key] for i in indices])
                    for field, key in fields.items() if field != "reverb_msd" or group == "reverb"
                })
                if any(not np.isfinite(v).all() for v in samples.values()):
                    raise ValueError(f"Nonfinite C3b score for {arm}/{group}")
                metrics[arm] = {k: weights @ v / totals for k, v in samples.items()}
                scorer = PooledFAD(embeddings["clean"][indices], embeddings[arm][indices])
                metrics[arm]["fad_clap"] = np.array([scorer(w) for w in weights])
            result["groups"][group] = {
                "clips": len(indices), "sources": n_sources,
                "systems": {arm: {k: float(v[0]) for k, v in m.items()} for arm, m in metrics.items()},
                "paired_contrasts": {
                    f"{arm}_minus_{ref}": {
                        metric: interval(v - metrics[ref][metric], n_sources, groups, metric == "fad_clap")
                        for metric, v in metrics[arm].items()
                    }
                    for arm in CANDIDATES for ref in ("A0", "base_ctf", LEARNED) if arm != ref
                },
            }
    failures = {}
    for arm in ARMS[2:]:
        entries = {}
        for tag in GUARDS:
            tagged = [row["sample_id"] for row in rows if tag in row["degradations"]]
            inputs = ("input", "A0", arm)
            means = {k: float(np.mean([spectral[sid][k]["guard_errors"][tag] for sid in tagged]))
                     for k in inputs} if tagged else {}
            if any(not np.isfinite(value) for value in means.values()):
                raise ValueError(f"Invalid guard value for {tag}")
            eligible = len(tagged) >= 10
            if eligible and means["input"] <= 1e-12:
                raise ValueError(f"Undefined guard normalizer for {tag}")
            delta = (means[arm] - means["A0"]) / means["input"] if eligible else None
            entries[tag] = {"n": len(tagged), "eligible": eligible, "mean_errors": means,
                            "normalized_vs_A0": delta, "violated": eligible and delta > 0.05}
        failures[arm] = [tag for tag, item in entries.items() if item["violated"]]
        result["guards"][arm] = {"attributes": entries, "violations": failures[arm]}
    scores = result["groups"]["all"]["systems"]
    winner, gates = select_candidate(scores, failures)
    result["decision"] = {"selected": winner, "gates": gates}
    write_json(out / "summary.json", result)
    if winner is not None:
        model = models[winner]
        write_json(out / "locked_c4_selection.json", {
            "selected": winner, "summary_sha256": sha(out / "summary.json"),
            "split_sha256": SPLIT_SHA, "validation_scores": scores, "gates": gates,
            "checkpoint_sha256": model["checkpoint_sha256"], "selected_epoch": model["epoch"],
            "inference_config": model["inference_config"], "infer_gamma_override": model.get("infer_gamma_override"),
        })
    print(f"C3b decision: {winner or 'all candidates failed the validation gates'}", flush=True)
