"""Render the frozen V5 C3b checkpoint with read-only decoder measurements."""
from __future__ import annotations

import argparse
import ast
import inspect
import io
import json
import time
from pathlib import Path
from textwrap import dedent

import numpy as np
import soundfile as sf
import torch

from scripts.extension import v5_core as core
from scripts.extension.v4_alignment import align_teacher_to_input
from scripts.extension.v4_models import compute_track_norm
from scripts.extension.v5_c3c_harm import ROOT, digest, read, write_json
from scripts.neural_codec_bypass.fallback_attributes import evaluator


SR = 44_100
M0 = "c4_v3_learned_gamma1"
RUN = Path("artifacts/10_extension/v5/post_c3b/r01")
RECEIPT = ROOT.parent / "references/c3b_references/c3b_references.json"
CACHES = (Path("tmp/c3c_audio"), Path("tmp/c3b_edge_inputs"))
EDGE = {"1458848_deg7": "clip", "1466090_deg4": "bright"}


def read_audio(relative_path, expected, frames):
    path = next((p / relative_path for p in CACHES if (p / relative_path).is_file()), None)
    if path is None or digest(path) != expected:
        raise ValueError(f"Missing or mismatched audio: {relative_path}")
    waveform, rate = sf.read(path, frames=frames, dtype="float32", always_2d=True)
    if rate != SR or waveform.shape != (frames, 2) or not np.isfinite(waveform).all():
        raise ValueError(f"Unexpected audio format: {path}")
    return waveform


def gather(scope):
    model = scope["self"]
    chunk_idx = len(model.measurements)
    start = model.starts[chunk_idx]
    teacher, predictive, rendered, original = (scope[name] for name in ("z_s_c", "f_w", "z_hat", "z_x_c"))
    residual = model.decoder.residual_scale * scope["rg"] * scope["r_ms"]
    shape = teacher.shape
    frequencies = torch.arange(shape[-2], device=teacher.device) * (SR / model.n_fft)
    times = torch.arange(shape[-1], device=teacher.device) * model.hop + start
    # Weight each analysis frame by its share in the track overlap-add.
    indices = times - start
    weight = model.window[indices.clamp(max=model.window.numel() - 1)] / model.window_sum[times.clamp(max=model.window_sum.numel() - 1)].clamp_min(1e-6)
    valid = (times >= model.pad) & (times < model.pad + model.frames) & (indices < model.window.numel())
    weight = weight * valid
    gate = scope["u_eff"]
    series = torch.stack([
        value.expand(shape)[0] for value in (
            scope["u_loc"], gate, scope["g_ms"], scope["gm_eff"], scope["gp"], scope["rg"],
            scope["gamma_bins"], (gate == 0).float(), (gate == 1).float(),
            (original.abs().square()), (teacher.abs().square()), (predictive.abs().square()),
            (rendered.abs().square()), (residual.abs().square()), (scope["u_p"] * scope["u_s"].conj()).real
        )
    ])
    names = ("u_loc", "u_eff", "g_ms", "gm_eff", "gp", "rg", "gamma", "u_zero", "u_one",
             "input_power", "a0_power", "predictive_power", "v5_power", "residual_power", "phase_cosine")
    high = int(torch.searchsorted(frequencies, 6000).item())
    bands = [*model.decoder.band_slices, (high, shape[-2])]
    edges = torch.tensor(bands, device=teacher.device)
    bins = torch.arange(shape[-2], device=teacher.device)
    membership = ((bins >= edges[:, :1]) & (bins < edges[:, 1:])).to(dtype=series.dtype)
    weighted_energy = teacher[0].abs().square() * weight

    def band_totals(per_bin):
        return per_bin @ membership.T

    raw = band_totals((series * weight).sum(dim=-1))
    weighted = band_totals((series * weighted_energy).sum(dim=-1))
    sums = torch.stack((raw, weighted)).permute(3, 0, 1, 2)
    raw_count = weight.sum() * (edges[:, 1] - edges[:, 0])
    broad = torch.stack((raw_count[:, None].expand(-1, 2), band_totals(weighted_energy.sum(dim=-1)).T), dim=1)
    radar_times = (scope["u_wb"].detach().cpu().numpy())[0]
    model.measurements.append(dict(
        start_sample=start - model.pad, radar=radar_times.tolist(),
        labels=names, weighted_numerators=sums.cpu().tolist(),
        denominators=broad.cpu().tolist(),
    ))
    waveforms = {"111": scope["y_hat"]}
    if model.factorial:
        teacher_phase = scope["u_s"]
        route_phase = scope["u_mix"] / scope["u_norm"]
        spectra = {"000": teacher, "predictive": predictive}
        for bits in ("001", "010", "011", "100", "101", "110"):
            mag = scope["mag_fused"] if bits[0] == "1" else scope["mag_s"]
            phase = route_phase if bits[1] == "1" else teacher_phase
            spectra[bits] = mag * phase + (residual if bits[2] == "1" else 0)
        for name, spectrum in spectra.items():
            waveforms[name] = core.ms_to_lr(core.istft_ms(
                spectrum, length=scope["n_samples"], n_fft=model.n_fft, hop=model.hop
            ))
    for name, wave in waveforms.items():
        if name not in model.wave_sums:
            model.wave_sums[name] = torch.zeros(2, model.window_sum.numel())
        length = model.window.numel()
        model.wave_sums[name][:, start:start + length] += wave[0].cpu() * model.window.cpu()


def instrument():
    original = core.V5BlindRouteNet._decode_blind_route
    tree = ast.parse(dedent(inspect.getsource(original)))
    func = tree.body[0]
    assignments = [
        index for index, node in enumerate(func.body)
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "y_hat" for t in node.targets)
    ]
    index, = assignments
    func.body.insert(index + 1, ast.parse("_gather(locals())").body[0])
    namespace = {**vars(core), "_gather": gather}
    exec(compile(ast.fix_missing_locations(tree), core.__file__, "exec"), namespace)
    return original, namespace[func.name]


def render(model, input_audio, teacher, original, smoke, factorial):
    model.frames = input_audio.shape[-1]
    length = 8 * SR
    model.pad = length // 2
    total = model.frames + length
    model.starts = list(range(0, total - length + 1, model.pad))
    if model.starts[-1] + length < total:
        model.starts.append(total - length)
    model.window = torch.hann_window(length, device=input_audio.device)
    model.window_sum = torch.zeros(total, device=input_audio.device)
    for start in model.starts:
        model.window_sum[start:start + length] += model.window
    model.measurements = []
    model.wave_sums = {}
    model.factorial = factorial
    full, _ = model.forward_track(input_audio, teacher)
    _, _, scale, _ = compute_track_norm(input_audio, teacher)
    rms_s = (teacher.float().square().mean() + 1e-12).sqrt().cpu()
    before, after, gains = {}, {}, {}
    samples = slice(model.pad, model.pad + model.frames)
    for name, accum in model.wave_sums.items():
        wave = accum[:, samples] / model.window_sum[samples].cpu().clamp_min(1e-6) * scale.cpu().reshape(())
        rms_y = (wave.float().square().mean() + 1e-12).sqrt()
        gain = rms_s / rms_y if rms_s > 1e-6 and rms_y > 1e-6 else 1.0
        before[name] = wave.T.contiguous().numpy()
        after[name] = (wave * gain).T.contiguous().numpy()
        gains[name] = float(gain)
    baseline = full[0].T.cpu().numpy()
    parity = float(np.max(np.abs(after["111"] - baseline)))
    if parity > 2e-6 or not all(np.isfinite(w).all() for w in after.values()):
        raise ValueError(f"Overlap-add parity failed: {parity}")
    after["111"] = baseline
    forward_diff = None
    if smoke:
        active = model._decode_blind_route
        try:
            model._decode_blind_route = original.__get__(model)
            uninstrumented, _ = model.forward_track(input_audio, teacher)
        finally:
            model._decode_blind_route = active
        forward_diff = float((full - uninstrumented).abs().max().cpu())
        if forward_diff > 2e-6:
            raise ValueError(f"Forward parity failed: {forward_diff}")
    return before, after, gains, parity, forward_diff


def roundtrip(signal, encoding):
    with io.BytesIO() as buffer:
        sf.write(buffer, signal, SR, format="WAV", subtype=encoding)
        buffer.seek(0)
        output, _ = sf.read(buffer, dtype="float32", always_2d=True)
    return output


def spectrum_metrics(wave):
    mono = torch.from_numpy(wave.mean(axis=1)).cuda()
    window = torch.hann_window(2048, device=mono.device)
    spectrum = torch.stft(mono, n_fft=2048, hop_length=512, window=window,
                          pad_mode="constant", return_complex=True)
    power = spectrum.abs().square()
    # The registered evaluator supplies a power spectrogram to librosa's
    # spectral_flatness, whose own exponent defaults to 2.
    floored = power.square().clamp_min(1e-10)
    flatness = (floored.log().mean(dim=0).exp() / floored.mean(dim=0)).cpu().numpy()
    bin_6k = (6000 * 2048 + SR - 1) // SR
    bright = float(power[bin_6k:-1].sum() / (power.sum() + 1e-10))
    return {"clip": float(flatness.mean()), "bright": bright}, flatness


def metric(wave):
    return spectrum_metrics(wave)[0]


def waveform_stats(wave):
    peak = float(np.abs(wave).max())
    rms = float(np.sqrt(np.mean(np.square(wave), dtype=np.float64)))
    return dict(peak=peak, rms=rms, crest=peak / max(rms, 1e-12),
                over_full_scale=int((np.abs(wave) > 1).sum()),
                near_full_scale=int((np.abs(wave) >= .999).sum()))


def export_diagnostics(before, after, clean, funcs):
    librosa = funcs["librosa"]
    clamped = np.clip(after, -1, 1)
    variants = {"X0": before, "X1": after, "X2": clamped,
                "X3": roundtrip(clamped, "PCM_24"), "X4": roundtrip(clamped, "PCM_16")}
    result = {}
    for seed in (42, 43, 44):
        rng = np.random.default_rng(seed)
        dither = (rng.random(after.shape, dtype=np.float32) - rng.random(after.shape, dtype=np.float32)) / 32768
        noisy = clamped + dither
        name = f"X5_seed_{seed}"
        variants[name] = roundtrip(np.clip(noisy, -1, 1), "PCM_16")
        result[name] = {"dither_saturation": int((np.abs(noisy) > 1).sum())}
    energy = librosa.feature.rms(y=after.mean(axis=1), frame_length=2048, hop_length=512)[0]
    baseline = spectrum_metrics(after)[1]
    for name, wave in variants.items():
        values, flatness = spectrum_metrics(wave)
        delta = flatness - baseline
        masks = {}
        for db in (-50, -60, -70):
            quiet = energy < 10 ** (db / 20)
            masks[str(db)] = dict(quiet_frames=int(quiet.sum()), quiet_delta=float(delta[quiet].sum()/len(delta)),
                                  active_delta=float(delta[~quiet].sum()/len(delta)), total_frames=len(delta))
        times = np.arange(len(delta)) * 512 / SR
        seconds = np.bincount(times.astype(int), weights=delta) / len(delta)
        result[name] = {**result.get(name, {}), **waveform_stats(wave), **values,
                        "errors": {tag: abs(value - clean[tag]) for tag, value in values.items()},
                        "flatness_delta": masks, "signed_by_second": seconds.tolist()}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, default=RUN)
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--shard", type=int, choices=range(8))
    parser.add_argument("--factorial", action="store_true")
    parser.add_argument("--checkpoint", type=Path, default=CACHES[1] / "learned/out/c4_v3_learned/best.pt")
    args = parser.parse_args()
    if args.smoke == (args.shard is not None):
        parser.error("Select either --smoke or --shard")
    torch.set_num_threads(4)
    recorded = read(ROOT / "summary.json")
    expected = recorded["checkpoints"][M0]["checkpoint_sha256"]
    if digest(args.checkpoint) != expected:
        raise ValueError("Checkpoint hash mismatch")
    checkpoint = torch.load(args.checkpoint, map_location="cpu", weights_only=True)
    cfg_names = ("hop", "gate_bias_init", "fixed_gamma_one", "u_deadzone_lo", "u_deadzone_hi")
    model = core.V5BlindRouteNet(**{name: checkpoint["inference_config"][name] for name in cfg_names})
    model.load_state_dict(checkpoint["model"], strict=True)
    model.infer_gamma_override = 1.0
    model = model.eval().cuda()
    original, probe = instrument()
    model._decode_blind_route = probe.__get__(model)
    refs = read(RECEIPT)
    assert refs["split_sha256"] == recorded["split_sha256"]
    registry = args.run / "c3c/registry.json"
    rows = {r["sample_id"]: r for r in read(registry)["gt_a0_manifest.csv"]["rows"]}
    sources = sorted({r["source_id"] for r in rows.values()})
    if args.smoke:
        ids = read(args.run / "c3c/smoke_ids.json")
        target = args.run / "c3c/smoke"
    else:
        chosen = set(sources[10 * args.shard:10 * (args.shard + 1)])
        ids = sorted(k for k, r in rows.items() if r["source_id"] in chosen)
        target = args.run / f"c3c/telemetry/shard_{args.shard}"
    target.mkdir(parents=True, exist_ok=True)
    protocol = dict(checkpoint_sha256=expected, registry_sha256=digest(registry), reference_sha256=digest(RECEIPT),
                    runner_sha256=digest(Path(__file__)), model_code_sha256=digest(Path(core.__file__)),
                    torch=str(torch.__version__), numpy=np.__version__, gpu=torch.cuda.get_device_name(),
                    gamma=1, factorial=args.factorial, smoke=args.smoke, ids=ids)
    receipt_path = target / "protocol.json"
    if receipt_path.exists() and read(receipt_path) != protocol:
        raise ValueError(f"Use a new run directory for a different protocol: {target}")
    write_json(receipt_path, protocol)
    funcs = evaluator().__globals__
    prior = read(ROOT / "spectral.json")
    for sid in ids:
        path = target / f"{sid}.json"
        if path.exists():
            result = read(path)
            assert result["sample_id"] == sid and result["checkpoint_sha256"] == expected
            continue
        row = rows[sid]
        frames = int(row["frames"])
        ref = Path("references/c3b_references")
        x = read_audio(ref / f"{sid}_input.flac", row["input_sha256"], frames)
        name = f"{row['source_id']}_clean.flac"
        clean = read_audio(ref / name, refs["files"][name], frames)
        a0 = read_audio(Path(sid) / row["path"], row["sha256"], frames)
        teacher = align_teacher_to_input(x.T, a0.T, max_lag=512).T
        xt, st = (torch.from_numpy(w.T.copy()).unsqueeze(0).cuda() for w in (x, teacher))
        started = time.monotonic()
        torch.cuda.reset_peak_memory_stats()
        with torch.inference_mode():
            before, after, gains, ola, forward = render(model, xt, st, original, args.smoke, args.factorial)
        expected_clean = metric(clean)
        exports = export_diagnostics(before["111"], after["111"], expected_clean, funcs)
        check = {tag: abs(exports["X4"]["errors"][tag] - prior[sid][M0]["guard_errors"][tag])
                 for tag in prior[sid][M0]["guard_errors"] if tag in expected_clean}
        if args.smoke and sid in EDGE and check[EDGE[sid]] > 1e-6:
            raise ValueError(f"C3b guard parity failed: {sid}, {check}")
        branches = {}
        if args.factorial:
            for key, wave in after.items():
                branches[key] = {"float": metric(wave),
                                 "pcm16": metric(roundtrip(np.clip(wave, -1, 1), "PCM_16"))}
        result = dict(sample_id=sid, source_id=row["source_id"], checkpoint_sha256=expected,
                      ola_max_abs=ola, original_max_abs=forward, c3b_guard_deltas=check,
                      rms_gains=gains, references={name: metric(wave) for name, wave in
                      (("clean", clean), ("input", x), ("A0", a0), ("A0_aligned", teacher))},
                      exports=exports, factorial=branches, chunks=model.measurements,
                      seconds=time.monotonic()-started, peak_mib=torch.cuda.max_memory_allocated() / 2**20)
        write_json(path, result)
        print(f"{sid} OK · {result['seconds']:.1f}s · {result['peak_mib']:.0f} MiB · parity {check}", flush=True)
    print(f"Completed {len(ids)} clips in {target}", flush=True)


if __name__ == "__main__":
    main()
