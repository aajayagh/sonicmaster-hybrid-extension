
"""Resume C3d comparisons from the registered C3c split and checkpoint."""
from __future__ import annotations

import argparse
import ast
import inspect
import json
import subprocess
from contextlib import contextmanager
from collections import defaultdict
from pathlib import Path
from textwrap import dedent

import numpy as np
import torch

from scripts.extension import v5_c3c_probe as probe
from scripts.extension.eval_dev import logmel
from scripts.extension.v4_losses import MultiResSTFTLoss
from scripts.extension.v4_runtime import spectral_scores
from scripts.extension.v5_c3c_harm import digest, read, write_csv, write_json
from scripts.extension.v5_c3d_guard_effects import BITS, effects, summarize
from scripts.extension.v5_c3e_worker import blind_features

M0 = probe.M0
REVERB = {"small", "big", "mix", "real"}
BASE_CTF = probe.CACHES[1] / "base/out/v5_base_ctf/best.pt"
CHECKPOINT = probe.CACHES[1] / "learned/out/c4_v3_learned/best.pt"
STRENGTHS = (0.25, 0.5, 0.75, 1.0)
SEEDS = (42, 43, 44)
# Feature slots from extract_standalone_blind_features. Input-only slots stay fixed.
A0_CUES = (0, 1, 2, 3, 4, 6, 7, 8, *range(13, 19), *range(22, 28))


def tensor(audio):
    return torch.from_numpy(np.ascontiguousarray(audio.T)).unsqueeze(0).cuda()


def add_candidate(scope, name, route):
    model = scope["self"]
    magnitude_gate = scope["g_ms"] + route * scope["gamma_bins"] * (1 - scope["g_ms"])
    magnitude = scope["mag_p"] * (1 - magnitude_gate) + scope["mag_s"] * magnitude_gate
    phasor = scope["u_p"] * (1 - route) + scope["u_s"] * route
    normalizer = (phasor.real.square() + phasor.imag.square() + 1e-6).sqrt()
    spectrum = magnitude * (phasor / normalizer)
    spectrum = spectrum + model.decoder.residual_scale * (1 - route) * scope["r_ms"]
    waveform = probe.core.ms_to_lr(probe.core.istft_ms(
        spectrum, length=scope["n_samples"], n_fft=model.n_fft, hop=model.hop,
    ))
    chunk = len(model.measurements) - 1
    start = model.starts[chunk]
    if name not in model.wave_sums:
        model.wave_sums[name] = torch.zeros(2, model.window_sum.numel())
    model.wave_sums[name][:, start:start + len(model.window)] += waveform[0].cpu() * model.window.cpu()


@contextmanager
def fix_norm(net, value):
    handle = net.in_norm.register_forward_hook(lambda *_: value)
    try:
        yield
    finally:
        handle.remove()


def capture(scope):
    probe.gather(scope)
    model = scope["self"]
    net = model.utility_net
    if model.save_features:
        model.captured.append(net.in_norm(scope["feats"]).detach().cpu().numpy())
    for strength in STRENGTHS if model.sweep else ():
        route = scope["u_eff"] + strength * (1 - scope["u_eff"])
        add_candidate(scope, f"r{strength:g}", route)
    if model.controls is None:
        return
    chunk = len(model.measurements) - 1
    loc = scope["u_loc"]
    samples = torch.arange(loc.shape[-1], device=loc.device) * model.hop + model.starts[chunk] - model.pad
    span = scope["dz_span"]
    low = model.u_deadzone_lo
    grid, radar, shifts, donors = model.controls
    def route(wideband):
        up = probe.core.upsample_gate_to_stft(wideband, loc.shape[-1], model.band_map_4)
        return torch.clamp((up-low)/span, 0, 1)
    for name, source in (("average", None), *shifts.items()):
        query = samples if source is None else (samples + source) % model.frames
        if source is None:
            mapped = radar.mean(dim=0, keepdim=True).expand(loc.shape[-1], -1)
        else:
            index = torch.searchsorted(grid, query.contiguous()).clamp(1, len(grid)-1)
            left, right = grid[index-1], grid[index]
            fraction = ((query - left)/(right-left)).clamp(0,1).unsqueeze(1)
            mapped = radar[index-1] * (1-fraction) + radar[index] * fraction
        by_bin = mapped[:, model.band_map_4].T[None, None, ...]
        valid = ((samples >= 0) & (samples < model.frames))[None,None,None,:]
        add_candidate(scope, name, torch.clamp((torch.where(valid, by_bin, loc)-low)/span,0,1))
    normalized = net.in_norm(scope["feats"])
    for name, replacement in (("zero", None), *donors.items()):
        changed = normalized.clone()
        changed[..., A0_CUES] = 0.0 if replacement is None else replacement[chunk][..., A0_CUES]
        with fix_norm(net, changed):
            logits = net.forward_dual(scope["feats"])[0] if model.use_iter_gamma else net(scope["feats"])
        add_candidate(scope,name,route(torch.sigmoid(logits)))


def control_schedule(case, timing, donors, device):
    # Radar centers are derived from the original chunk spans. Average
    # overlapping observations at each center with their Hann weights.
    frames = int(case["frames"])
    centers = defaultdict(list)
    for chunk in timing:
        radio = np.array(chunk["radar"], dtype=np.float32)
        phase = (np.arange(len(radio)) + .5) / len(radio)
        locations = np.rint(8 * probe.SR * phase).astype(int) + chunk["start_sample"]
        for sample, row, weight in zip(locations, radio, np.sin(np.pi*phase)**2, strict=True):
            if 0 <= sample < frames:
                centers[sample].append((row, weight))
    grid = sorted(centers)
    values = np.stack([np.average([v for v,_ in centers[t]], axis=0, weights=[w for _,w in centers[t]])
                       for t in grid]).astype(np.float32)
    shifts = {f"shift{seed}": int(np.random.default_rng(seed + int(case["source_id"])).integers(frames//4,3*frames//4))
              for seed in SEEDS}
    return (torch.tensor(grid,device=device),torch.from_numpy(values).to(device),shifts,
            {key: torch.from_numpy(value).to(device) for key,value in donors.items()})



def build_model(checkpoint):
    expected = read(probe.ROOT / "summary.json")["checkpoints"][M0]["checkpoint_sha256"]
    if digest(checkpoint) != expected:
        raise ValueError("C3b checkpoint hash mismatch")
    saved = torch.load(checkpoint, map_location="cpu", weights_only=True)
    keys = ("hop", "gate_bias_init", "fixed_gamma_one", "u_deadzone_lo", "u_deadzone_hi")
    model = probe.core.V5BlindRouteNet(**{key: saved["inference_config"][key] for key in keys})
    model.load_state_dict(saved["model"], strict=True)
    model.infer_gamma_override = 1.0
    original = probe.core.V5BlindRouteNet._decode_blind_route
    tree = ast.parse(dedent(inspect.getsource(original)))
    function = tree.body[0]
    index, = (i for i, node in enumerate(function.body)
              if isinstance(node, ast.Assign)
              and any(isinstance(t, ast.Name) and t.id == "y_hat" for t in node.targets))
    function.body.insert(index + 1, ast.parse("_capture(locals())").body[0])
    namespace = {**vars(probe.core), "_capture": capture}
    exec(compile(ast.fix_missing_locations(tree), probe.core.__file__, "exec"), namespace)
    model._decode_blind_route = namespace[function.name].__get__(model)
    return model.eval().cuda(), original


def load_base_ctf():
    expected = read(probe.ROOT / "summary.json")["checkpoints"]["base_ctf"]["checkpoint_sha256"]
    if digest(BASE_CTF) != expected:
        raise ValueError("C3b Base-CTF checkpoint hash mismatch")
    saved = torch.load(BASE_CTF,map_location="cpu",weights_only=True)
    config = saved["inference_config"]
    model = probe.core.V5BaseCTFNet(hop=config["hop"],gate_bias_init=config["gate_bias_init"])
    model.load_state_dict(saved["model"],strict=True)
    return model.eval().cuda()


def base_wave(model, x, a0):
    out, _ = model.forward_track(x, a0)
    rms_a0 = (a0.square().mean()+1e-12).sqrt()
    rms_out = (out.square().mean()+1e-12).sqrt()
    if rms_a0 > 1e-6 and rms_out > 1e-6:
        out *= rms_a0 / rms_out
    return out[0].T.cpu().numpy()


def read_case(row, receipt):
    sid, source, frames = row["sample_id"], row["source_id"], int(row["frames"])
    refs = Path("references/c3b_references")
    input_audio = probe.read_audio(refs / f"{sid}_input.flac", row["input_sha256"], frames)
    name = f"{source}_clean.flac"
    clean = probe.read_audio(refs / name, receipt["files"][name], frames)
    a0 = probe.read_audio(Path(sid) / row["path"], row["sha256"], frames)
    teacher = probe.align_teacher_to_input(input_audio.T, a0.T, max_lag=512).T
    return clean, input_audio, a0, teacher


def stereo_ratio(wave):
    mid = wave.mean(axis=1)
    side = (wave[:, 0] - wave[:, 1]) * 0.5
    energy = np.sum(np.square(mid), dtype=np.float64)
    side_energy = np.sum(np.square(side), dtype=np.float64)
    return float(side_energy / (energy + side_energy)) if energy + side_energy > 1e-12 else None


def direction(values):
    x, s, y, c = (values[name] for name in ("input", "A0_aligned", "111", "clean"))
    if None in (x, s, y, c):
        return None
    movement = (y - s) * (s - x)
    return {"values": values,
            "a0_improved": abs(s-c) < abs(x-c),
            "harmful_reversal": movement < 0 and abs(s-c) < abs(x-c) and abs(y-c) > abs(s-c),
            "overshoot": movement > 0 and (y-c) * (s-c) <= 0 and abs(y-c) > abs(s-c)}


def score_audio(waves, clean, input_audio, tags, perceptual, scratch, source):
    perceptual_waves = {"clean":clean} if perceptual else None
    clean_tensor = tensor(clean)
    mrstft = MultiResSTFTLoss().cuda()
    cm, xm = clean.mean(axis=1), input_audio.mean(axis=1)
    clean_mel = logmel(cm)
    evaluate = probe.evaluator()
    msd = evaluate.__globals__["modulation_spectrum_distance"]
    output = {}
    for name, wave in waves.items():
        pcm = probe.roundtrip(np.clip(wave, -1, 1), "PCM_16") if name not in {"A0", "input", "A0_aligned"} else wave
        ssim, kl = spectral_scores(clean_mel, pcm.T)
        ym = pcm.mean(axis=1)
        detail = evaluate(cm, xm, ym, sorted(tags - REVERB), clean, input_audio, pcm)
        errors = {}
        for tag, item in detail.items():
            value = item.get("abs_error_after", item.get("cosine_abs_error_after"))
            if value is not None and np.isfinite(value):
                errors[tag] = float(value)
        entry = {"mrstft": float(mrstft(tensor(pcm), clean_tensor)),
                 "mrstft_float": float(mrstft(tensor(wave), clean_tensor)),
                 "ssim": ssim, "kl1000": kl,
                 "msd": float(msd(cm, ym, fs=probe.SR)) if tags & REVERB else None, "errors": errors}
        if perceptual_waves is not None:
            perceptual_waves[name] = pcm
        if not all(np.isfinite(entry[key]) for key in ("mrstft", "mrstft_float", "ssim", "kl1000")):
            raise ValueError(f"Nonfinite metric for {name}")
        output[name] = entry
    if perceptual_waves is not None:
        try:
            np.savez(scratch, **perceptual_waves)
            perceptual.stdin.write(json.dumps({"path": str(scratch), "source":source}) + "\n")
            perceptual.stdin.flush()
            line = perceptual.stdout.readline()
            if not line:
                raise RuntimeError("Perceptual scorer stopped. See perceptual.log.")
            result = json.loads(line)
            for name in output:
                output[name].update(pq=result["pq"][name], embedding=result["embedding"][name])
            output["A0"]["clean_embedding"] = result["embedding"]["clean"]
        finally:
            scratch.unlink(missing_ok=True)
    return output


def pooled_fad(clean, out):
    mean_distance = np.square(clean.mean(axis=0) - out.mean(axis=0)).sum()
    x = (clean - clean.mean(axis=0)) / np.sqrt(len(clean) - 1)
    y = (out - out.mean(axis=0)) / np.sqrt(len(out) - 1)
    cross_trace = np.linalg.svd(x @ y.T, compute_uv=False).sum()
    return float(max(0, mean_distance + np.square(x).sum() + np.square(y).sum() - 2 * cross_trace))


def aggregate_controls(folder, cases):
    controls = [name for name in cases[0]["metrics"] if name in {"zero","average"} or name.startswith(("shift","shuffle"))]
    records, summary = [], {}
    sources = sorted({case["source_id"] for case in cases})
    index = np.searchsorted(sources,[case["source_id"] for case in cases])
    draws = np.random.default_rng(42).multinomial(len(sources),np.full(len(sources),1/len(sources)),size=10_000)
    for name in controls:
        arm = []
        for case in cases:
            measurements = case["metrics"]
            current, baseline = measurements[name], measurements["111"]
            arm.append(dict(sample_id=case["sample_id"],source_id=case["source_id"],arm=name,
                            mrstft=current["mrstft"],delta_mrstft=current["mrstft"]-baseline["mrstft"],
                            pq=current.get("pq"),delta_pq=current["pq"]-baseline["pq"] if "pq" in current else None))
        delta = np.array([r["delta_mrstft"] for r in arm])
        bootstrap_delta = (draws @ np.bincount(index,weights=delta)) / (draws @ np.bincount(index))
        summary[name] = dict(mean_delta_mrstft=float(delta.mean()),ci95=np.quantile(bootstrap_delta,[.025,.975]).tolist())
        records.extend(arm)
    write_csv(folder/"controls.csv",records)
    write_json(folder/"control_summary.json",summary)


def aggregate(folder, cases):
    rows, selected, directions = [], [], []
    baseline = {name:[] for name in ("input","A0","A0_aligned","base_ctf") if name in cases[0]["metrics"]}
    for case in cases:
        sid, source, metrics = case["sample_id"], case["source_id"], case["metrics"]
        for key in baseline:
            baseline[key].append(metrics[key]["mrstft"])
        for name, details in case["direction"].items():
            if details is not None:
                directions.append(dict(sample_id=sid, source_id=source, attribute=name,
                                       **details["values"], a0_improved=details["a0_improved"],
                                       harmful_reversal=details["harmful_reversal"], overshoot=details["overshoot"]))
        for key in ("mrstft", "mrstft_float", "ssim", "kl1000", "msd", "pq"):
            if key not in metrics["111"] or metrics["111"][key] is None:
                continue
            sign = -1 if key in {"ssim", "pq"} else 1
            losses = {bits: sign * metrics[bits][key] for bits in BITS}
            rows.append(dict(sample_id=sid, source_id=source, metric=key,
                             encoding="float" if key == "mrstft_float" else "pcm16", **effects(losses)))
        loss = {name: values["mrstft"] for name, values in metrics.items()}
        arms1 = ("111", "A0")
        arms2 = (*arms1, *(bits for bits in BITS if bits != "111"))
        o1 = min(arms1, key=loss.__getitem__)
        o2 = min(arms2, key=loss.__getitem__)
        selected.append(dict(sample_id=sid, source_id=source, m0=loss["111"],
                             o1=o1, o1_loss=loss[o1], o2=o2, o2_loss=loss[o2]))
    write_csv(folder / "effects.csv", rows)
    write_csv(folder / "direction_ms.csv", directions)
    grouped_directions = defaultdict(list)
    case_index = {case["sample_id"]:case for case in cases}
    for item in directions:
        case = case_index[item["sample_id"]]
        for tag in ["all", *case["tags"]]:
            grouped_directions[(item["attribute"],tag)].append(item)
    direction_summary = {}
    for (attribute, tag), entries in grouped_directions.items():
        if not any(e["a0_improved"] for e in entries):
            continue
        sources = sorted({e["source_id"] for e in entries})
        source_ids = np.searchsorted(sources,[e["source_id"] for e in entries])
        count = np.bincount(source_ids,weights=[e["a0_improved"] for e in entries])
        hurt = np.bincount(source_ids,weights=[e["harmful_reversal"] for e in entries])
        draws = np.random.default_rng(42).multinomial(len(sources),np.full(len(sources),1/len(sources)),size=10_000)
        draw_count = draws @ count
        good = draw_count > 0
        fractions = (draws[good] @ hurt)/draw_count[good]
        direction_summary[f"{attribute}/{tag}"] = {
            "clips":len(entries),"sources":len(sources),"a0_improved":int(count.sum()),
            "harmful_reversals":int(hurt.sum()),"conditional_ci95":np.quantile(fractions,[.025,.975]).tolist(),
        }
    write_json(folder / "direction_ms_ci.json",direction_summary)
    write_csv(folder / "oracle_choices.csv", selected)
    write_json(folder / "interaction_ci.json", summarize(rows))
    names = ("m0", "o1_loss", "o2_loss")
    sources = sorted({row["source_id"] for row in selected})
    index = np.searchsorted(sources, [row["source_id"] for row in selected])
    bootstrap = np.random.default_rng(42).multinomial(
        len(sources), np.full(len(sources), 1 / len(sources)), size=10_000,
    )
    metrics = {key: np.array([row[key] for row in selected]) for key in names}
    comparisons = {}
    for label, a, b in (("O1_vs_M0", "m0", "o1_loss"), ("O2_vs_O1", "o1_loss", "o2_loss")):
        a_sums = bootstrap @ np.bincount(index, weights=metrics[a])
        gains = 1 - (bootstrap @ np.bincount(index, weights=metrics[b])) / np.maximum(a_sums, 1e-12)
        comparisons[label] = {"reduction": float(1-metrics[b].sum()/max(metrics[a].sum(),1e-12)),
                              "ci95": np.quantile(gains, [.025,.975]).tolist()}
    perceptual = all("pq" in case["metrics"]["111"] for case in cases)
    secondary = {}
    strength = {}
    guard_report = {}
    for action in ("m0", "o1", "o2"):
        guard_sums = defaultdict(lambda: [0.0, 0.0, 0])
        for case, choice in zip(cases, selected, strict=True):
            entries = case["metrics"]
            chosen = entries["111" if action == "m0" else choice[action]]
            for tag, baseline_error in entries["input"]["errors"].items():
                if tag in entries["A0"]["errors"] and tag in chosen["errors"]:
                    stats = guard_sums[tag]
                    stats[0] += chosen["errors"][tag] - entries["A0"]["errors"][tag]
                    stats[1] += baseline_error
                    stats[2] += 1
        guard_report[action] = {tag: {"clips":v[2],"guard":v[0]/v[1] if v[1]>0 else None}
                                for tag,v in guard_sums.items()}
    if "r1" in cases[0]["metrics"]:
        options = ("111", "r0.25", "r0.5", "r0.75", "r1")
        for metric in ("mrstft","mrstft_float"):
            values = np.array([[case["metrics"][name][metric] for name in options] for case in cases])
            picked = np.argmin(values, axis=1)
            interior = values.min(axis=1)
            endpoints = values[:, (0,-1)].min(axis=1)
            fixed_index = int(np.argmin(values.mean(axis=0)))
            fixed = values[:, fixed_index]
            def relative_gain(reference):
                num = bootstrap @ np.bincount(index,weights=interior)
                den = bootstrap @ np.bincount(index,weights=reference)
                return {"mean":float(1-interior.sum()/reference.sum()),
                        "ci95":np.quantile(1-num/np.maximum(den,1e-12),[.025,.975]).tolist()}
            strength[metric] = {
                "mean_by_r":dict(zip(options,values.mean(axis=0).tolist(),strict=True)),
                "strongest_fixed":options[fixed_index],
                "vs_endpoints":relative_gain(endpoints), "vs_fixed":relative_gain(fixed),
                "interior_clips":int(np.count_nonzero((picked>0)&(picked<len(options)-1)&(endpoints-interior>1e-6))),
            }
        write_json(folder / "strength_summary.json", strength)
        write_csv(folder / "strength.csv", [
            dict(sample_id=case["sample_id"], source_id=case["source_id"], arm=name,
                 **{m: case["metrics"][name][m] for m in ("mrstft","mrstft_float")})
            for case in cases for name in options
        ])
    if perceptual and len(cases)>1:
        from threadpoolctl import threadpool_limits
        clean = np.array([c["metrics"]["A0"]["clean_embedding"] for c in cases])
        with threadpool_limits(2):
            for key in ("m0", "o1", "o2"):
                entries = [c["metrics"]["111" if key == "m0" else choice[key]]
                           for c, choice in zip(cases, selected, strict=True)]
                secondary[key] = {"pq": float(np.mean([e["pq"] for e in entries])),
                                  "fad": pooled_fad(clean, np.array([e["embedding"] for e in entries]))}
    write_json(folder / "oracle_screen.json", {"clips": len(cases), "sources": len(sources),
               "loss": "MR-STFT L/R + Mid/Side", "perceptual_available": perceptual,
               "baseline_mean": {k: float(np.mean(v)) for k, v in baseline.items()},
               "comparisons": comparisons, "secondary": secondary, "guards":guard_report, "strength":strength,
               "baseline_parity": {key: max(case["parity"][key] for case in cases) for key in cases[0]["parity"]},
               "status": "spectral screen; do not promote from oracle alone"})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", required=True, type=Path)
    parser.add_argument("--checkpoint", type=Path, default=CHECKPOINT)
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--sweep", action="store_true")
    parser.add_argument("--controls", action="store_true")
    parser.add_argument("--smoke-limit", type=int)
    parser.add_argument("--perceptual-dir", type=Path)
    parser.add_argument("--perceptual-python", type=Path, default=Path("tools/eval-env/Scripts/python.exe"))
    args = parser.parse_args()
    torch.set_num_threads(3)
    folder = args.run / ("c3d_controls" if args.controls else (("c3d_smoke_perceptual" if args.perceptual_dir else "c3d_smoke_full") if args.smoke else
                        ("c3d" if args.perceptual_dir else "c3d_spectral")))
    clips = folder / "clips"
    clips.mkdir(parents=True, exist_ok=True)
    registry = args.run / "c3c/registry.json"
    parity = read(probe.ROOT / "spectral.json")
    manifest = {row["sample_id"]:row for row in read(registry)["val_manifest.csv"]["rows"]}
    ids = read(args.run / "c3c/smoke_ids.json") if args.smoke else sorted(manifest)
    if args.smoke_limit is not None:
        if not args.smoke or not 2 <= args.smoke_limit <= len(ids):
            parser.error("--smoke-limit requires --smoke and at least two IDs")
        ids = ids[:args.smoke_limit]
    rows = {row["sample_id"]:row for row in read(registry)["gt_a0_manifest.csv"]["rows"]}
    receipt = read(probe.RECEIPT)
    model, original = build_model(args.checkpoint)
    base_model = load_base_ctf() if not args.controls else None
    model.sweep = args.sweep
    model.controls = None
    model.save_features = not args.controls and not args.smoke
    context = dict(registry=digest(registry), checkpoint=digest(args.checkpoint), implementation=digest(Path(__file__)),
                   perceptual=str(args.perceptual_dir), sweep=args.sweep, controls=args.controls,
                   base_ctf=digest(BASE_CTF) if base_model is not None else None, ids=ids)
    context["scorer_hashes"] = {
        "attribute": digest(Path("SonicMaster/evaluation/evaluate_control_multiple_degs_mass.py")),
        "probe": digest(Path(probe.__file__)),
        "v5": digest(Path(probe.core.__file__)),
    }
    if args.perceptual_dir:
        lock = read(args.perceptual_dir / "v36_scorers.json")
        for name, record in lock.items():
            path = args.perceptual_dir / name
            if path.stat().st_size != record["bytes"] or digest(path) != record["sha256"]:
                raise ValueError(f"Scorer artifact hash mismatch: {name}")
        context["perceptual_hashes"] = {name:record["sha256"] for name,record in lock.items()}
        context["perceptual_worker"] = digest(Path(__file__).with_name("v5_c3d_perceptual.py"))
    protocol = folder / "protocol.json"
    if protocol.exists() and read(protocol) != context:
        raise ValueError(f"Different scoring protocol in {folder}")
    write_json(protocol, context)
    feature_cache = args.run / "c3d_features"
    feature_cache.mkdir(exist_ok=True)
    experiment_donors = {}
    if args.controls:
        case_paths = {p.stem: p for p in (args.run/"c3c/telemetry").glob("shard_*/*.json") if p.name!="protocol.json"}
        source_groups = defaultdict(list)
        for sid in ids:
            source_groups[rows[sid]["source_id"]].append(sid)
        sources = sorted(source_groups)
        for seed in SEEDS:
            order = np.random.default_rng(seed).permutation(sources)
            next_source = dict(zip(order, np.roll(order,1), strict=True))
            experiment_donors[seed] = {sid: source_groups[next_source[source]][index]
                                      for source,group in source_groups.items() for index,sid in enumerate(group)}
        write_json(folder/"cue_donors.json",experiment_donors)
    perceptual = None
    log = None
    if args.perceptual_dir:
        log = (folder / "perceptual.log").open("a", encoding="utf8")
        perceptual = subprocess.Popen(
            [str(args.perceptual_python), "-u", "-m", "scripts.extension.v5_c3d_perceptual", str(args.perceptual_dir)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=log, text=True,
        )
        if perceptual.stdout.readline().strip() != "ready":
            raise RuntimeError("Perceptual scorer did not start. See perceptual.log.")
    try:
        cases = []
        with torch.inference_mode():
            for sid in ids:
                target = clips / (sid+".json")
                if target.is_file():
                    cases.append(read(target))
                    continue
                clean, input_audio, a0, teacher = read_case(rows[sid], receipt)
                if args.controls:
                    donors = {f"shuffle{seed}": np.load(feature_cache/f"{roster[sid]}.npy",allow_pickle=False)
                              for seed,roster in experiment_donors.items()}
                    model.controls = control_schedule(rows[sid],read(case_paths[sid])["chunks"],donors,"cuda")
                model.captured = []
                xt, st = tensor(input_audio), tensor(teacher)
                _, waves, _, ola, forward = probe.render(model,xt,st,original,args.smoke,not args.controls)
                if base_model is not None:
                    waves["base_ctf"] = base_wave(base_model,xt,st)
                inference_features = None
                if model.save_features:
                    captured = np.stack(model.captured)
                    np.save(feature_cache/f"{sid}.npy",captured,allow_pickle=False)
                    normalized = np.concatenate(list(captured),axis=1).mean(axis=(0,1,2)).tolist()
                    inference_features = blind_features(
                        xt[0],st[0],tensor(waves["predictive"])[0],tensor(waves["111"])[0],
                        model.measurements,normalized,
                    )
                waves.update(input=input_audio, A0=a0, A0_aligned=teacher)
                tags = set(manifest[sid]["degradations_specifics"].split(";")) - {""}
                metrics = score_audio(waves, clean, input_audio, tags, perceptual, folder / "perceptual_clip.npz", rows[sid]["source_id"])
                signed = {"hf": {}, "side": {}}
                for name, wave in {**waves, "clean":clean}.items():
                    if name in {"input","A0","A0_aligned","111","predictive","clean"}:
                        signed["hf"][name] = probe.metric(wave)["bright"]
                        signed["side"][name] = stereo_ratio(wave)
                case = {"sample_id": sid, "source_id": rows[sid]["source_id"], "metrics":metrics,"tags":sorted(tags),"features":inference_features,
                        "direction": {key:direction(values) for key,values in signed.items()},
                        "parity": {"overlap_add": ola, "a0_stft_wave":float(np.max(np.abs(waves["000"]-teacher))) if "000" in waves else None,
                                   "m0_ssim":abs(metrics["111"]["ssim"]-parity[sid][M0]["ssim"]),
                                   "m0_kl1000":abs(metrics["111"]["kl1000"]-parity[sid][M0]["kl1000"])}}
                if args.smoke:
                    case["parity"]["forward"] = forward
                write_json(target, case)
                cases.append(case)
                print(f"{len(cases)}/{len(ids)} {sid} scored", flush=True)
        (aggregate_controls if args.controls else aggregate)(folder, cases)
    finally:
        if perceptual is not None:
            perceptual.stdin.close()
            perceptual.wait(timeout=60)
            log.close()



if __name__ == "__main__":
    main()

