"""Summarize the extended Pilot Val action audit using source-clustered bootstrap."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr


def main(out):
    with (out / "per_clip.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    with np.load(out / "action_cells.npz", allow_pickle=False) as archive:
        cells = archive["values"]
        if archive["ids"].tolist() != [r["sample_id"] for r in rows]:
            raise ValueError("Cell measurements and clip IDs differ")
    if len(rows) != 560 or len({r["sample_id"] for r in rows}) != 560 or len({r["source_id"] for r in rows}) != 80:
        raise ValueError("Expected the complete Pilot Val split")
    rng = np.random.default_rng(20261119)
    masks = {
        "all": np.ones(560, dtype=bool),
        "reverb": np.array([r["is_rev"] == "1" for r in rows]),
        "clip": np.array([r["is_clip"] == "1" for r in rows]),
        "other": np.array([r["is_nr_noclip"] == "1" for r in rows]),
    }
    for tag in ("small", "big", "mix", "real"):
        mask = np.array([tag in r["degs"].split("|") for r in rows])
        if len({r["source_id"] for r, match in zip(rows, mask) if match}) >= 10:
            masks[f"reverb_{tag}"] = mask
    reports = {}
    bins = [0, .1, .25, .35, .45, .55, .57, .75, 1.01]
    probabilities = np.array([float(r["u_wb_mean"]) for r in rows])

    def summarize(x, y, blocks, draws):
        def rho(a, b):
            if np.ptp(a) == 0 or np.ptp(b) == 0:
                return None
            return float(spearmanr(a, b).statistic)

        confidence = []
        for draw in draws:
            ix = np.concatenate([blocks[i] for i in draw])
            score = rho(x[ix], y[ix])
            if score is not None:
                confidence.append(score)
        curve = []
        for lower, upper in zip(bins[:-1], bins[1:]):
            selected = y[(x >= lower) & (x < upper)]
            if selected.size:
                curve.append(dict(lo=lower, hi=upper, n=len(selected), mean_gain=float(selected.mean()),
                                  win_rate=float(np.mean(selected > 0))))
        return dict(n=len(x), spearman=rho(x, y), ci95=np.percentile(confidence, [2.5, 97.5]).tolist()
                    if confidence else None, mean_gain=float(y.mean()), win_rate=float(np.mean(y > 0)), curve=curve)

    for name, mask in masks.items():
        clip_ix = np.flatnonzero(mask)
        groups = {}
        for i, j in enumerate(clip_ix):
            groups.setdefault(rows[j]["source_id"], []).append(i)
        if not groups:
            continue
        blocks = list(groups.values())
        draws = rng.integers(len(blocks), size=(2000, len(blocks)))
        item = {"sources": len(blocks), "clips": len(clip_ix)}
        for metric in ("modulation", "logmag"):
            deltas = np.array([float(rows[i][f"delta_{metric}"]) for i in clip_ix])
            item[f"clip_{metric}"] = summarize(probabilities[clip_ix], deltas, blocks, draws)
        cell_mask = cells[clip_ix, 2].reshape(len(clip_ix), -1) > 0
        cell_blocks = [np.flatnonzero(np.repeat(np.isin(np.arange(len(clip_ix)), ix), cell_mask.shape[1])[cell_mask.ravel()])
                       for ix in blocks]
        probs = cells[clip_ix, 0].reshape(cell_mask.shape)[cell_mask]
        gains = cells[clip_ix, 1].reshape(cell_mask.shape)[cell_mask]
        item["cell_modulation"] = summarize(probs, gains, cell_blocks, draws)
        item["logmag_mean_by_action"] = {key.removeprefix("logmag_"): float(np.mean([float(rows[i][key]) for i in clip_ix]))
                                         for key in rows[0] if key.startswith("logmag_")}
        reports[name] = item
        print(f"Summarized {name}: {len(clip_ix)} clips, {len(blocks)} sources", flush=True)
    (out / "action_benefit.json").write_text(json.dumps(reports, indent=2, allow_nan=False), encoding="utf-8")


def plot(out):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    reports = json.loads((out / "action_benefit.json").read_text(encoding="utf-8"))
    figure, axes = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
    for axis, metric, label in zip(axes, ("modulation", "logmag"), ("Modulation", "Log-magnitude")):
        for group, group_label in (("reverb", "Reverb"), ("clip", "Clipping"), ("other", "Neither")):
            curve = reports[group][f"clip_{metric}"]["curve"]
            centers = [(r["lo"] + min(r["hi"], 1)) / 2 for r in curve]
            means = [r["mean_gain"] for r in curve]
            axis.plot(centers, means, "o-", label=group_label)
        axis.axhline(0, color="0.55", linewidth=0.7)
        axis.set(xlim=(0, 1), xlabel="Mean radar score per clip", ylabel=f"{label} error reduction")
    axes[0].legend(frameon=False)
    figure.savefig(out / "action_benefit.png", dpi=160)
    plt.close(figure)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--plot-only", action="store_true")
    args = parser.parse_args()
    if not args.plot_only:
        main(args.out)
    plot(args.out)
