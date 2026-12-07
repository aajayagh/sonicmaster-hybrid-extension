"""Score and summarize Oracle E1-E5 + B2 Dev 280 exports using exact matched_dev_recheck protocol."""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.metadata as _im
import json
import sys
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np
import soundfile as sf
import torch

_orig_im_version = _im.version


def _safe_im_version(pkg: str):
    v = _orig_im_version(pkg)
    return np.__version__ if (pkg == "numpy" and v is None) else v


_im.version = _safe_im_version

ROOT = Path(r"d:\SonicMaster_Reproducing")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "SonicMaster" / "evaluation"))
sys.path.append(str(ROOT / "tools/eval-env/Lib/site-packages"))

import evaluate_control_multiple_degs_mass as attr_eval  # noqa: E402
from scripts.extension.eval_dev import logmel  # noqa: E402
from scripts.extension.v4_clap import matched_embeddings  # noqa: E402
from scripts.extension.v4_rescore_dev import fad  # noqa: E402
from scripts.extension.v4_rescore_perceptual import load_clap  # noqa: E402
from scripts.extension.v4_runtime import spectral_scores  # noqa: E402
from scripts.neural_codec_bypass.fallback_attributes import evaluator  # noqa: E402

RECHECK = ROOT / "artifacts/10_extension/v4/matched_dev_recheck"
V3_ORIG_DIR = ROOT / "artifacts/10_extension/v5/matched_dev_v5_blind_route_v3"
DEFAULT_OUT = ROOT / "artifacts/10_extension/v5/oracle_b2_dev280"
CHECKPOINTS = ROOT / "tmp/rescore_failure_segments"
REVERB_SET = {"small", "big", "mix", "real"}
ATTRIBUTES = (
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
NEW_ARMS = (
    "B2_gamma1",
    "B2_thr_050_075",
    "E1_oracle_xs",
    "E2_oracle_ps",
    "E3_oracle_indep",
    "E4_oracle_ps_gamma1",
    "E5_no_align",
)
SUMMARY_ARMS = ("input", "A0", "E0_v3_orig", *NEW_ARMS)


def save_json(path: Path, obj: object) -> None:
    tmp = path.with_suffix(path.suffix + ".part")
    tmp.write_text(json.dumps(obj, indent=2, allow_nan=False), encoding="utf-8")
    tmp.replace(path)


def read_wav(path: Path, frames: int) -> np.ndarray:
    audio, rate = sf.read(str(path), frames=frames, dtype="float32", always_2d=True)
    if rate != 44100 or len(audio) != frames:
        raise ValueError(f"Extent mismatch in {path}: got {(len(audio), rate)}, expected {(frames, 44100)}")
    return np.repeat(audio, 2, axis=1) if audio.shape[1] == 1 else audio


def arm_wav_path(rec: dict, arm: str, out_dir: Path) -> Path:
    sid = rec["sample_id"]
    if arm in ("clean", "input", "A0"):
        return ROOT / rec["paths"][arm]
    if arm == "E0_v3_orig":
        return V3_ORIG_DIR / "out_wav" / f"{sid}.wav"
    return out_dir / "out_wav" / arm / f"{sid}.wav"


def run_spectral(manifest: list[dict], out_dir: Path, workers: int, resume: bool) -> None:
    t0 = time.time()
    spec_path = out_dir / "spectral.json"
    arms_to_compute = ("input", "A0", "E0_v3_orig", *NEW_ARMS)

    existing_map: dict[tuple[str, str], dict] = {}
    if resume and spec_path.is_file():
        for row in json.loads(spec_path.read_text(encoding="utf-8")):
            existing_map[(row["sample_id"], row["arm"])] = row

    recheck_spec = {
        (r["sample_id"], r["arm"]): r
        for r in json.loads((RECHECK / "spectral.json").read_text(encoding="utf-8"))
    }
    evaluate_fn = evaluator()

    @lru_cache(maxsize=48)
    def clean_ref(rel_path: str, frames: int):
        c = read_wav(ROOT / rel_path, frames)
        cm = c.mean(axis=1)
        return c, cm, logmel(cm)

    def score_clip(rec: dict) -> list[dict]:
        sid = rec["sample_id"]
        src = rec["source_id"]
        frames = int(rec["frames"])
        degs = rec["degradations"]
        is_rev = bool(set(degs) & REVERB_SET)
        active = [d for d in degs if d not in REVERB_SET]

        needed_arms = [a for a in arms_to_compute if (sid, a) not in existing_map]
        if not needed_arms:
            return [existing_map[(sid, a)] for a in arms_to_compute]

        c, cm, ref_mel = clean_ref(rec["paths"]["clean"], frames)
        x = read_wav(ROOT / rec["paths"]["input"], frames)
        xm = x.mean(axis=1)

        out_rows: list[dict] = []
        for arm in arms_to_compute:
            if (sid, arm) in existing_map:
                out_rows.append(existing_map[(sid, arm)])
                continue

            if arm in ("input", "A0") and (sid, arm) in recheck_spec:
                base = recheck_spec[(sid, arm)]
                msd_val = None
                if is_rev:
                    y_arr = x if arm == "input" else read_wav(arm_wav_path(rec, arm, out_dir), frames)
                    msd_val = float(attr_eval.modulation_spectrum_distance(cm, y_arr.mean(axis=1), fs=44100))
                out_rows.append(
                    {
                        "sample_id": sid,
                        "source_id": src,
                        "arm": arm,
                        "ssim": float(base["ssim"]),
                        "kl1000": float(base["kl1000"]),
                        "msd": msd_val,
                        "errors": dict(base["errors"]),
                    }
                )
                continue

            y = read_wav(arm_wav_path(rec, arm, out_dir), frames)
            ym = y.mean(axis=1)
            ssim, kl = spectral_scores(ref_mel, y.T)
            details = evaluate_fn(cm, xm, ym, active, c, x, y)
            errors = {}
            for deg, fields in details.items():
                val = fields.get("abs_error_after", fields.get("cosine_abs_error_after"))
                if val is not None and np.isfinite(val):
                    errors[deg] = float(val)
            msd_val = float(attr_eval.modulation_spectrum_distance(cm, ym, fs=44100)) if is_rev else None
            out_rows.append(
                {
                    "sample_id": sid,
                    "source_id": src,
                    "arm": arm,
                    "ssim": float(ssim),
                    "kl1000": float(kl),
                    "msd": msd_val,
                    "errors": errors,
                }
            )
        return out_rows

    print(f"Scoring spectral, guards, and Reverb MSD across {len(arms_to_compute)} arms (workers={workers})...", flush=True)
    all_rows: list[dict] = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for i, res_list in enumerate(pool.map(score_clip, manifest), 1):
            all_rows.extend(res_list)
            if i % 35 == 0 or i == len(manifest):
                print(f"  spectral {i}/{len(manifest)} in {time.time() - t0:.1f}s", flush=True)
    save_json(spec_path, all_rows)
    print(f"Saved {spec_path} ({len(all_rows)} rows)", flush=True)


def run_clap(manifest: list[dict], out_dir: Path, resume: bool) -> None:
    t0 = time.time()
    clap_path = out_dir / "clap_embeddings.npz"
    ids = [r["sample_id"] for r in manifest]
    frames = [int(r["frames"]) for r in manifest]

    recheck_clap = np.load(RECHECK / "clap_embeddings.npz", allow_pickle=False)
    assert list(recheck_clap["ids"]) == ids

    embeddings: dict[str, np.ndarray] = {
        "clean": recheck_clap["clean"].astype(np.float64),
        "A0": recheck_clap["A0"].astype(np.float64),
    }
    if resume and clap_path.is_file():
        with np.load(clap_path, allow_pickle=False) as old:
            if list(old["ids"]) == ids:
                for k in old.files:
                    if k != "ids" and k not in embeddings:
                        embeddings[k] = old[k].astype(np.float64)

    need_arms = [a for a in ("input", "E0_v3_orig", *NEW_ARMS) if a not in embeddings]
    if need_arms:
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        clap_model = load_clap(torch, device)
        with torch.inference_mode():
            for arm in need_arms:
                paths = [arm_wav_path(r, arm, out_dir) for r in manifest]
                emb = matched_embeddings(clap_model, paths, frames, batch_size=8).astype(np.float64)
                if not np.isfinite(emb).all():
                    raise ValueError(f"Non-finite CLAP embeddings for {arm}")
                embeddings[arm] = emb
                print(f"  CLAP {arm}: {emb.shape} in {time.time() - t0:.1f}s", flush=True)
        del clap_model
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

    tmp_npz = clap_path.with_suffix(".npz.part")
    with tmp_npz.open("wb") as stream:
        np.savez(stream, ids=np.array(ids), **embeddings)
    tmp_npz.replace(clap_path)
    print(f"Saved {clap_path} (arms={sorted(embeddings.keys())})", flush=True)


def run_pq(manifest: list[dict], out_dir: Path, batch_size: int = 3) -> None:
    from audiobox_aesthetics.infer import initialize_predictor

    t0 = time.time()
    ids = [r["sample_id"] for r in manifest]
    pq_path = out_dir / "pq.json"
    prog_path = out_dir / "pq_progress.json"

    progress: dict[str, float] = json.loads(prog_path.read_text(encoding="utf-8")) if prog_path.is_file() else {}
    cached_pq = json.loads((RECHECK / "pq.json").read_text(encoding="utf-8"))
    assert cached_pq["ids"] == ids
    v3_csv = {r["sample_id"]: float(r["pq"]) for r in csv.DictReader((V3_ORIG_DIR / "per_sample.csv").open(encoding="utf-8"))}

    scores: dict[str, list[float]] = {
        "A0": [float(v) for v in cached_pq["scores"]["A0"]],
        "E0_v3_orig": [float(v3_csv[sid]) for sid in ids],
    }

    arms_to_score = ("input", *NEW_ARMS)
    needs: dict[str, list[tuple[str, str]]] = defaultdict(list)
    wave_info: dict[str, tuple[Path, int]] = {}
    for arm in arms_to_score:
        for rec in manifest:
            sid = rec["sample_id"]
            frames = int(rec["frames"])
            path = arm_wav_path(rec, arm, out_dir)
            arr = read_wav(path, frames)
            key = hashlib.sha256(arr.tobytes()).hexdigest()
            needs[key].append((arm, sid))
            wave_info[key] = (path, frames)

    pending = [k for k in needs if k not in progress]
    print(f"Scoring Audiobox PQ: {len(needs)} unique signals, {len(pending)} pending (batch_size={batch_size})", flush=True)

    if pending:
        predictor = initialize_predictor(str(CHECKPOINTS / "audiobox_checkpoint.pt"))
        i = 0
        bs = max(1, int(batch_size))
        while i < len(pending):
            chunk_keys = pending[i : i + bs]
            try:
                inputs = [
                    {"path": torch.from_numpy(read_wav(wave_info[k][0], wave_info[k][1]).T.astype(np.float32)), "sample_rate": 44100}
                    for k in chunk_keys
                ]
                preds = predictor.forward(inputs)
                for k, res_p in zip(chunk_keys, preds, strict=True):
                    progress[k] = float(res_p["PQ"])
                i += len(chunk_keys)
                if i % 60 == 0 or i >= len(pending):
                    save_json(prog_path, progress)
                    print(f"  PQ {i}/{len(pending)} in {time.time() - t0:.1f}s", flush=True)
            except RuntimeError as exc:
                if "out of memory" in str(exc).lower() and bs > 1:
                    bs = 1
                    if torch.cuda.is_available():
                        torch.cuda.empty_cache()
                    print("  CUDA OOM in Audiobox PQ; falling back to batch_size=1", flush=True)
                else:
                    raise
        save_json(prog_path, progress)

    by_arm_sid: dict[str, dict[str, float]] = {a: {} for a in arms_to_score}
    for key, refs in needs.items():
        val = progress[key]
        for arm, sid in refs:
            by_arm_sid[arm][sid] = val
    for arm in arms_to_score:
        scores[arm] = [by_arm_sid[arm][sid] for sid in ids]

    save_json(pq_path, {"ids": ids, "scores": scores})
    print(f"Saved {pq_path} in {time.time() - t0:.1f}s", flush=True)


def run_summarize(manifest: list[dict], out_dir: Path, n_boot: int = 2000, seed: int = 42) -> None:
    ids = [r["sample_id"] for r in manifest]
    spec_rows = json.loads((out_dir / "spectral.json").read_text(encoding="utf-8"))
    values: dict[tuple[str, str], dict] = {(r["sample_id"], r["arm"]): r for r in spec_rows}
    expected_keys = {(sid, arm) for sid in ids for arm in SUMMARY_ARMS}
    if set(values.keys()) != expected_keys:
        missing = expected_keys - set(values.keys())
        raise ValueError(f"Spectral coverage mismatch: missing={len(missing)}")

    pq_data = json.loads((out_dir / "pq.json").read_text(encoding="utf-8"))
    assert pq_data["ids"] == ids
    for arm in SUMMARY_ARMS:
        for sid, score in zip(ids, pq_data["scores"][arm], strict=True):
            values[(sid, arm)]["pq"] = float(score)

    with np.load(out_dir / "clap_embeddings.npz", allow_pickle=False) as z:
        assert list(z["ids"]) == ids
        embeddings = {arm: z[arm].astype(np.float64) for arm in ("clean", *SUMMARY_ARMS)}

    # Parity verification against matched_dev_v5_blind_route_v3/summary.json
    v3_ref = json.loads((V3_ORIG_DIR / "summary.json").read_text(encoding="utf-8"))
    e0_all_ssim = float(np.mean([values[(sid, "E0_v3_orig")]["ssim"] for sid in ids]))
    e0_all_kl = float(np.mean([values[(sid, "E0_v3_orig")]["kl1000"] for sid in ids]))
    e0_all_pq = float(np.mean([values[(sid, "E0_v3_orig")]["pq"] for sid in ids]))
    e0_all_fad = fad(embeddings["clean"], embeddings["E0_v3_orig"])
    parity_e0 = {
        "ssim_diff": abs(e0_all_ssim - v3_ref["groups"]["all"]["ssim"]),
        "kl1000_diff": abs(e0_all_kl - v3_ref["groups"]["all"]["kl1000"]),
        "pq_diff": abs(e0_all_pq - v3_ref["groups"]["all"]["pq"]),
        "fad_diff": abs(e0_all_fad - v3_ref["groups"]["all"]["fad_clap"]),
    }
    print(f"E0_v3_orig parity diffs vs matched_dev_v5_blind_route_v3: {parity_e0}", flush=True)
    if max(parity_e0.values()) > 1e-5:
        raise ValueError(f"E0_v3_orig parity check exceeded 1e-5: {parity_e0}")

    selectors: dict[str, list[int]] = {"all": [], "single": [], "multiple": [], "reverb": [], "nonreverb": [], "clip": []}
    for i, rec in enumerate(manifest):
        degs = set(rec["degradations"])
        selectors["all"].append(i)
        selectors["single" if len(degs) == 1 else "multiple"].append(i)
        selectors["reverb" if (degs & REVERB_SET) else "nonreverb"].append(i)
        if "clip" in degs:
            selectors["clip"].append(i)

    rng = np.random.default_rng(seed)
    groups: dict[str, dict] = {}
    contrasts: dict[str, dict] = {}

    for gname, indices in selectors.items():
        sub_ids = [ids[i] for i in indices]
        src_ids = sorted({manifest[i]["source_id"] for i in indices})
        blocks = {s: [] for s in src_ids}
        for j, i in enumerate(indices):
            blocks[manifest[i]["source_id"]].append(j)
        cluster_idx = list(blocks.values())
        draws = rng.integers(len(src_ids), size=(n_boot, len(src_ids)))

        metrics = ("ssim", "kl1000", "pq", "msd") if gname == "reverb" else ("ssim", "kl1000", "pq")
        data = {arm: {m: np.array([values[(sid, arm)][m] for sid in sub_ids], dtype=np.float64) for m in metrics} for arm in SUMMARY_ARMS}
        emb_sub = {arm: embeddings[arm][indices] for arm in ("clean", *SUMMARY_ARMS)}

        sys_summary = {}
        for arm in SUMMARY_ARMS:
            row_s = {m: float(data[arm][m].mean()) for m in metrics}
            row_s["fad_clap"] = fad(emb_sub["clean"], emb_sub[arm])
            sys_summary[arm] = row_s
        groups[gname] = {"n_clips": len(indices), "n_sources": len(src_ids), "systems": sys_summary}

        g_con: dict[str, dict] = {}
        counts = np.array([len(ix) for ix in cluster_idx], dtype=np.float64)
        denom = counts[draws].sum(axis=1)
        for arm in (*NEW_ARMS, "E0_v3_orig"):
            for base in ("E0_v3_orig", "A0"):
                if arm == base:
                    continue
                res_b = {}
                for m in metrics:
                    deltas = data[arm][m] - data[base][m]
                    sums = np.array([deltas[ix].sum() for ix in cluster_idx], dtype=np.float64)
                    sampled = sums[draws].sum(axis=1) / denom
                    res_b[m] = {
                        "mean": float(deltas.mean()),
                        "ci95": [float(x) for x in np.percentile(sampled, [2.5, 97.5])],
                    }
                g_con[f"{arm}_vs_{base}"] = res_b
        contrasts[gname] = g_con

    # 15 Attribute Guards Audit
    guards: dict[str, dict] = {}
    violations_by_arm: dict[str, list[str]] = {arm: [] for arm in SUMMARY_ARMS}
    for attr in ATTRIBUTES:
        matched_idx = [i for i, sid in enumerate(ids) if all(attr in values[(sid, arm)]["errors"] for arm in SUMMARY_ARMS)]
        if not matched_idx:
            continue
        matched = [ids[i] for i in matched_idx]
        err = {arm: float(np.mean([values[(sid, arm)]["errors"][attr] for sid in matched])) for arm in SUMMARY_ARMS}
        eligible = len(matched) >= 10 and not attr.endswith("_msd") and err["input"] > 1e-12
        norm = {arm: (err[arm] - err["A0"]) / err["input"] for arm in SUMMARY_ARMS} if err["input"] > 1e-12 else {}
        for arm in SUMMARY_ARMS:
            if eligible and norm.get(arm, 0.0) > 0.05:
                violations_by_arm[arm].append(attr)
        guards[attr] = {
            "n": len(matched),
            "eligible": eligible,
            "errors": err,
            "normalized_vs_A0": norm,
            "violations": [arm for arm in SUMMARY_ARMS if eligible and norm.get(arm, 0.0) > 0.05],
        }

    # Bootstrap CI on clip spectral flatness error (n=48)
    clip_err_ci: dict[str, dict] = {}
    clip_indices = selectors["clip"]
    clip_ids = [ids[i] for i in clip_indices]
    clip_srcs = sorted({manifest[i]["source_id"] for i in clip_indices})
    clip_blocks = {s: [] for s in clip_srcs}
    for j, i in enumerate(clip_indices):
        clip_blocks[manifest[i]["source_id"]].append(j)
    c_cluster = list(clip_blocks.values())
    c_draws = rng.integers(len(clip_srcs), size=(n_boot, len(clip_srcs)))
    c_counts = np.array([len(ix) for ix in c_cluster], dtype=np.float64)
    c_denom = c_counts[c_draws].sum(axis=1)
    for arm in (*NEW_ARMS, "E0_v3_orig"):
        clip_err_ci[arm] = {}
        for base in ("E0_v3_orig", "A0"):
            if arm == base:
                continue
            deltas = np.array(
                [values[(sid, arm)]["errors"]["clip"] - values[(sid, base)]["errors"]["clip"] for sid in clip_ids],
                dtype=np.float64,
            )
            sums = np.array([deltas[ix].sum() for ix in c_cluster], dtype=np.float64)
            sampled = sums[c_draws].sum(axis=1) / c_denom
            clip_err_ci[arm][f"vs_{base}"] = {
                "mean": float(deltas.mean()),
                "ci95": [float(x) for x in np.percentile(sampled, [2.5, 97.5])],
            }

    infer_meta_path = out_dir / "infer_meta.json"
    e5_diag = json.loads(infer_meta_path.read_text(encoding="utf-8")).get("e5_summary_diag", {}) if infer_meta_path.is_file() else {}

    summary = {
        "n_clips": len(ids),
        "n_sources": len({r["source_id"] for r in manifest}),
        "parity_e0_v3_orig": parity_e0,
        "groups": groups,
        "violations_by_arm": violations_by_arm,
        "clip_flatness_err_ci": clip_err_ci,
        "e5_diag": e5_diag,
    }
    save_json(out_dir / "summary.json", summary)
    save_json(out_dir / "guard_audit.json", guards)
    save_json(out_dir / "bootstrap_ci.json", contrasts)

    # Render Markdown table
    lines: list[str] = [
        "# Kết Quả Chẩn Đoán Oracle E1–E5 & B2 Trên Dev 280 (`V5-BlindRoute-v3` Đóng Băng)",
        "",
        f"- **Checkpoint:** `v5_blind_route_v3/best.pt` (`0` giờ train mới, `N = {len(ids)}` clips / `{summary['n_sources']}` nguồn)",
        f"- **Parity `E0_v3_orig` vs `matched_dev_v5_blind_route_v3`:** `max_diff = {max(parity_e0.values()):.2e}`",
        "",
        "## 1. Bảng So Sánh Tổng Hợp (All 280 / Reverb 106 / Non-Reverb 174 / Clip 48)",
        "",
        "| Arm | All SSIM ↑ | All KL×1000 ↓ | All FAD ↓ | All PQ ↑ | Rev PQ ↑ | Rev FAD ↓ | Rev MSD ↓ | NonRev PQ ↑ | Clip PQ ↑ | Clip Err×10⁶ ↓ | Guards Fail |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for arm in SUMMARY_ARMS:
        g_all = groups["all"]["systems"][arm]
        g_rev = groups["reverb"]["systems"][arm]
        g_nr = groups["nonreverb"]["systems"][arm]
        g_cl = groups["clip"]["systems"][arm]
        clip_err = guards["clip"]["errors"][arm] * 1e6
        fails = ", ".join(violations_by_arm[arm]) if violations_by_arm[arm] else "0/15"
        lines.append(
            f"| `{arm}` | {g_all['ssim']:.4f} | {g_all['kl1000']:.4f} | {g_all['fad_clap']:.4f} | "
            f"{g_all['pq']:.4f} | {g_rev['pq']:.4f} | {g_rev['fad_clap']:.4f} | {g_rev['msd']:.4f} | "
            f"{g_nr['pq']:.4f} | {g_cl['pq']:.4f} | {clip_err:.3f} | {fails} |"
        )

    lines.extend(
        [
            "",
            "## 2. Chênh Lệch Theo Cặp (`Source-Clustered Bootstrap 95% CI`, B=2000) So Với `E0_v3_orig`",
            "",
            "| Arm vs `E0_v3_orig` | ΔAll PQ (95% CI) | ΔRev PQ (95% CI) | ΔAll SSIM (95% CI) | ΔAll KL×1000 (95% CI) | ΔRev MSD (95% CI) |",
            "|---|---:|---:|---:|---:|---:|",
        ]
    )
    for arm in NEW_ARMS:
        ca = contrasts["all"][f"{arm}_vs_E0_v3_orig"]
        cr = contrasts["reverb"][f"{arm}_vs_E0_v3_orig"]
        lines.append(
            f"| `{arm}` | {ca['pq']['mean']:+.4f} [{ca['pq']['ci95'][0]:+.4f}, {ca['pq']['ci95'][1]:+.4f}] | "
            f"{cr['pq']['mean']:+.4f} [{cr['pq']['ci95'][0]:+.4f}, {cr['pq']['ci95'][1]:+.4f}] | "
            f"{ca['ssim']['mean']:+.4f} [{ca['ssim']['ci95'][0]:+.4f}, {ca['ssim']['ci95'][1]:+.4f}] | "
            f"{ca['kl1000']['mean']:+.4f} [{ca['kl1000']['ci95'][0]:+.4f}, {ca['kl1000']['ci95'][1]:+.4f}] | "
            f"{cr['msd']['mean']:+.4f} [{cr['msd']['ci95'][0]:+.4f}, {cr['msd']['ci95'][1]:+.4f}] |"
        )

    if e5_diag:
        lines.extend(
            [
                "",
                "## 3. Chẩn Đoán E5 (Lag & Bất Đồng Pha Trên `E0_v3_orig`)",
                "",
                f"- **Clip có lag != 0 trước căn chỉnh:** `{e5_diag.get('lag_nonzero_count')}/{e5_diag.get('n_clips')}` "
                f"(mean |lag| = `{e5_diag.get('lag_abs_samples_mean', 0):.1f}` mẫu / `{e5_diag.get('lag_abs_ms_mean', 0):.2f} ms`, "
                f"p95 = `{e5_diag.get('lag_abs_samples_p95', 0):.1f}` mẫu / `{e5_diag.get('lag_abs_ms_p95', 0):.2f} ms`, "
                f"max = `{e5_diag.get('lag_abs_samples_max')}` mẫu)",
                f"- **Cosine pha có trọng số năng lượng `cos(P, S)`:** toàn phổ = `{e5_diag.get('cos_ps_energy_mean', 0):.4f}` | "
                f"0–1k = `{e5_diag.get('cos_ps_b0_mean', 0):.4f}` | 1–4k = `{e5_diag.get('cos_ps_b1_mean', 0):.4f}` | "
                f"4–12k = `{e5_diag.get('cos_ps_b2_mean', 0):.4f}` | 12–22k = `{e5_diag.get('cos_ps_b3_mean', 0):.4f}`",
                f"- **Tỷ lệ ô TF gần triệt tiêu (`|u_mix| < 0.2`):** toàn bộ ô = `{100.0 * e5_diag.get('cancel_lt02_all_mean', 0):.2f}%` | "
                f"ô đang mở cổng (`gp > 0.05`) = `{100.0 * e5_diag.get('cancel_lt02_active_gp05_mean', 0):.2f}%`",
            ]
        )

    (out_dir / "results_table.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Saved summary, guard_audit, bootstrap_ci, and results_table.md to {out_dir}", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--steps", nargs="+", default=["all"], choices=("all", "spectral", "clap", "pq", "summarize"))
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--pq-batch-size", type=int, default=3)
    ap.add_argument("--resume", action="store_true")
    args = ap.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((RECHECK / "manifest.json").read_text(encoding="utf-8"))
    assert len(manifest) == 280

    steps = ["spectral", "clap", "pq", "summarize"] if "all" in args.steps else args.steps
    if "spectral" in steps:
        run_spectral(manifest, args.out_dir, workers=args.workers, resume=args.resume)
    if "clap" in steps:
        run_clap(manifest, args.out_dir, resume=args.resume)
    if "pq" in steps:
        run_pq(manifest, args.out_dir, batch_size=args.pq_batch_size)
    if "summarize" in steps:
        run_summarize(manifest, args.out_dir)


if __name__ == "__main__":
    main()
