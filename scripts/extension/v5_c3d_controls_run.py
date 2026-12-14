"""Run the registered V5 gate controls using the frozen C3d scorer."""
from __future__ import annotations

from collections import defaultdict
import json
from pathlib import Path
import zipfile

import numpy as np
import torch
from audiobox_aesthetics.infer import initialize_predictor

from scripts.extension import v5_c3d_score as score
from scripts.extension.v5_c3c_harm import digest, read, write_json

probe = score.probe
ARMS = ("zero", "average", *(f"shift{seed}" for seed in score.SEEDS),
        *(f"shuffle{seed}" for seed in score.SEEDS))


def donor_maps(ids, registry):
    by_source = defaultdict(list)
    for sid in ids:
        by_source[registry[sid]["source_id"]].append(sid)
    sources = sorted(by_source)
    maps = {}
    for seed in score.SEEDS:
        order = np.random.default_rng(seed).permutation(sources)
        donors = dict(zip(order, np.roll(order, 1), strict=True))
        maps[seed] = {sid: by_source[donors[source]][index]
                      for source, group in by_source.items() for index, sid in enumerate(group)}
        for sid, donor in maps[seed].items():
            assert registry[sid]["source_id"] != registry[donor]["source_id"]
            assert registry[sid]["frames"] == registry[donor]["frames"]
    return maps


def install_instrumentation():
    original_capture, original_add = score.capture, score.add_candidate

    def measure(scope, name, route):
        model = scope["self"]
        start = model.starts[len(model.measurements) - 1]
        steps = torch.arange(route.shape[-1], device=route.device) * model.hop
        positions = steps + start
        valid = (positions >= model.pad) & (positions < model.pad + model.frames)
        hann = model.window[steps.clamp(max=len(model.window)-1)]
        divisor = model.window_sum[positions.clamp(max=len(model.window_sum)-1)].clamp_min(1e-6)
        weight = scope["mag_s"].square() * (valid * hann / divisor)
        gm = scope["g_ms"] + route * scope["gamma_bins"] * (1 - scope["g_ms"])
        totals = torch.stack(((weight * gm).sum(), (weight * route).sum(), weight.sum())).cpu().numpy()
        model.routing[name] += totals

    def add(scope, name, route):
        measure(scope, name, route)
        original_add(scope, name, route)

    def capture(scope):
        original_capture(scope)
        if scope["self"].controls is not None:
            measure(scope, "111", scope["u_eff"])
            original_add(scope, "identity", scope["u_eff"])

    score.add_candidate = add
    score.capture = capture


def baseline(model, original, row, reference):
    clean, x, a0, aligned = score.read_case(row, reference)
    x_t, s_t = score.tensor(x), score.tensor(aligned)
    model.controls = None
    model.save_features = True
    model.captured = []
    _, waveforms, _, _, _ = probe.render(model, x_t, s_t, original, False, False)
    return clean, x, a0, aligned, x_t, s_t, waveforms["111"], model.measurements, np.stack(model.captured)


def pq_scores(predictor, waves):
    scores = {}
    for name, wave in waves.items():
        pcm = probe.roundtrip(np.clip(wave, -1, 1), "PCM_16")
        result, = predictor.forward([dict(path=torch.from_numpy(pcm.T.copy()), sample_rate=probe.SR)])
        scores[name] = float(result["PQ"])
    return scores


def run(work, checkpoint, weights, partitions):
    torch.set_num_threads(3)
    registry = read(work / "c3c/registry.json")
    rows = {row["sample_id"]: row for row in registry["gt_a0_manifest.csv"]["rows"]}
    manifest = {row["sample_id"]: row for row in registry["val_manifest.csv"]["rows"]}
    ids = sorted(manifest)
    assert len(ids) == 560
    donors = donor_maps(ids, rows)
    reference = read(probe.RECEIPT)
    target = work / "c3d_controls"
    target.mkdir(exist_ok=True)
    mount = Path("/kaggle/input")
    predecessors = ("sc203-v5-c3d-r04-local100-v1", "sc203-v5-c3d-r04-last280-v1",
                    "sc203-v5-c3d-r04-recover-local-v1")
    feature_files = {}
    for path in mount.rglob("*.npy"):
        if path.parent.name == "c3d_features" and any(slug in path.parts for slug in predecessors):
            feature_files[path.stem] = path
    print(f"Mounted {len(feature_files)} registered donor feature maps", flush=True)
    install_instrumentation()
    model, original = score.build_model(checkpoint)
    model.sweep = False
    lock = read(weights / "v36_scorers.json")
    aq = weights / "audiobox_checkpoint.pt"
    assert digest(aq) == lock[aq.name]["sha256"]
    predictor = initialize_predictor(str(aq))
    prior = read(probe.ROOT / "spectral.json")
    split_ids = ids[partitions[0]:partitions[1]]
    cache = {}
    write_json(target / "contract.json", {
        "ids": split_ids, "arms": list(ARMS), "donors": donors, "checkpoint_sha256": digest(checkpoint),
        "protocol_sha256": digest(work / "c3c/registry.json"), "audiobox_sha256": digest(aq),
        "implementation_sha256": digest(Path(__file__)),
    })
    with torch.inference_mode(), zipfile.ZipFile(target / "cases.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        for ordinal, sid in enumerate(split_ids, 1):
            donor_ids = {f"shuffle{seed}": roster[sid] for seed, roster in donors.items()}
            for donor in donor_ids.values():
                if donor not in cache:
                    cache[donor] = (np.load(feature_files[donor], allow_pickle=False)
                                    if donor in feature_files else baseline(model, original, rows[donor], reference)[-1])
            clean, x, a0, aligned, x_t, s_t, m0, timing, cues = baseline(model, original, rows[sid], reference)
            arrays = {name: cache[donor] for name, donor in donor_ids.items()}
            assert all(array.shape == cues.shape and np.isfinite(array).all() for array in arrays.values())
            model.controls = score.control_schedule(rows[sid], timing, arrays, "cuda")
            model.routing = defaultdict(lambda: np.zeros(3, dtype=np.float64))
            model.save_features = False
            _, waves, _, ola, _ = probe.render(model, x_t, s_t, original, False, False)
            parity = max(float(np.max(np.abs(waves["111"] - m0))),
                         float(np.max(np.abs(waves.pop("identity") - m0))))
            if parity > 2e-6:
                raise ValueError(f"Unchanged intervention parity {sid}: {parity}")
            tags = set(manifest[sid]["degradations_specifics"].split(";")) - {""}
            evaluated = score.score_audio({**waves, "input": x, "A0": a0}, clean, x, tags,
                                          None, target / "unused.npz", rows[sid]["source_id"])
            for arm, value in pq_scores(predictor, waves).items():
                evaluated[arm]["pq"] = value
            routes = {name: dict(a0_magnitude=float(value[0] / max(value[2], 1e-12)),
                                 a0_phase=float(value[1] / max(value[2], 1e-12)))
                      for name, value in model.routing.items()}
            item = {"sample_id": sid, "source_id": rows[sid]["source_id"], "controls": evaluated,
                    "routing": routes, "ola_max_abs": ola, "identity_max_abs": parity,
                    "m0_ssim_delta": evaluated["111"]["ssim"] - prior[sid][score.M0]["ssim"],
                    "shifts_samples": model.controls[2], "donors": donor_ids}
            archive.writestr(f"{sid}.json", json.dumps(item, allow_nan=False))
            if ordinal % 10 == 0 or ordinal <= 2:
                print(f"C3d.4 {ordinal}/{len(split_ids)} {sid} parity={parity:.3g}", flush=True)
    print(f"Complete: {len(split_ids)} verified control cases", flush=True)
