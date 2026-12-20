"""Build the paired table, confidence intervals and two figures from verified output."""

import argparse
import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import soundfile as sf
from scipy.signal import welch

from .assets import ROOT
from .engine import RECIPES
from .evaluate import ARMS, cohort
from .listen import verify_audio

BLUE, GREEN, RED, INK = "#32669a", "#027469", "#b44e19", "#172b46"
KEYS = ("ssim", "kl1000", "abs_rms_db")
LABELS = {"input": "Input", "A0": "SonicMaster (A0)", "v3": "V3", "v4": "V4"}
for key, (parent, mode) in RECIPES.items():
    LABELS[key] = LABELS[parent] + r" + EQ\_M2" + (" (half)" if mode == "EQ_M2_HALF" else "")
GROUPS = [("A0",)] + [(key, key + "_eq_m2", key + "_eq_m2_half") for key in ("input", "v3", "v4")]
COMPARISONS = [(v + tag, v) for tag in ("_eq_m2", "_eq_m2_half") for v in ("v3", "v4", "input")]
plt.rcParams.update(
    {
        "font.size": 8,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK,
        "ytick.color": INK,
        "axes.edgecolor": "#8a9bb0",
        "axes.linewidth": 0.55,
        "pdf.fonttype": 42,
        "font.family": "DejaVu Sans",
    }
)


def spectra(audio, target):
    receipt = json.loads((audio / "run.json").read_text())
    verify_audio(audio, receipt)
    fig, (axes, deltas) = plt.subplots(
        2, 2, sharey="row", sharex=True, figsize=(4.8, 2.04), height_ratios=[2.15, 1]
    )
    for ax, delta, base in zip(axes, deltas, ("v3", "v4")):
        curves = {}
        for key, label, color, style in [
            ("input", "Degraded input", "#78858c", "--"),
            (base, "Restored", BLUE, "-"),
            (base + "_eq_m2", "+ EQ_M2", RED, "-"),
        ]:
            y, sr = sf.read(audio / (key + ".wav"))
            f, power = welch(y, sr, nperseg=8192, axis=0)
            edges = np.geomspace(40, 21000, 100)
            xs, db = [], []
            for lo, hi in zip(edges[:-1], edges[1:]):
                p = power[(f >= lo) & (f < hi)]
                if len(p):
                    xs.append(np.sqrt(lo * hi))
                    db.append(10 * np.log10(max(float(p.mean()), 1e-15)))
            curves[key] = np.array(db)
            ax.semilogx(xs, db, style, lw=0.95, color=color, label=label)
        change = curves[base + "_eq_m2"] - curves[base]
        delta.axhline(0, ls="--", color="#708190", lw=0.65)
        delta.semilogx(xs, change, color=GREEN, lw=1)
        delta.fill_between(xs, 0, change, color=GREEN, alpha=0.12)
        delta.tick_params(length=2, pad=2, labelsize=7)
        delta.minorticks_off()
        delta.grid(axis="x", color="#d9e0e8", lw=0.38)
        delta.spines[["right", "top"]].set_visible(False)
        delta.locator_params(axis="y", nbins=3)
        ax.set_xticks([50, 200, 1000, 4000, 16000], ["50", "200", "1k", "4k", "16k"])
        ax.set_xlim(36, 23000)
        ax.text(0.05, 0.09, base.upper(), transform=ax.transAxes, weight="bold")
        ax.minorticks_off()
        ax.grid(color="#d9e0e8", lw=0.38)
        ax.spines[["right", "top"]].set_visible(False)
        ax.tick_params(length=2, pad=2, labelsize=7)
    axes[0].set_ylabel("PSD (dB/Hz)", fontsize=7, labelpad=1)
    deltas[0].set_ylabel("Δ dB", fontsize=7, labelpad=3)
    fig.text(0.54, 0.015, "Frequency (Hz)", ha="center", fontsize=7)
    fig.legend(
        *axes[0].get_legend_handles_labels(),
        ncol=3,
        loc="upper center",
        bbox_to_anchor=(0.54, 1.01),
        frameon=False,
        fontsize=7.4,
        handletextpad=0.4,
    )
    fig.subplots_adjust(left=0.108, right=0.973, bottom=0.17, top=0.85, wspace=0.12, hspace=0.22)
    fig.savefig(target, metadata={"CreationDate": None})
    plt.close(fig)


def read_panel(csv_file):
    rows = cohort()
    expected = {r["sample_id"]: r["source_id"] for r in rows}
    data = {}
    with csv_file.open() as f:
        for row in csv.DictReader(f):
            sid, arm = row["sample_id"], row["method"]
            if (
                (sid, arm) in data
                or expected.get(sid) != row["source_id"]
                or arm not in ARMS
                or (row["parent"], row["controller"]) != RECIPES.get(arm, ("", ""))
            ):
                raise ValueError(f"Unexpected observation {sid}/{arm}")
            data[sid, arm] = [float(row[k]) for k in (*KEYS, "peak")]
    if len(data) != len(ARMS) * len(rows):
        raise ValueError("Incomplete panel")
    vals = {arm: np.array([data[s, arm] for s in expected]) for arm in ARMS}
    if not all(np.isfinite(v).all() for v in vals.values()):
        raise ValueError("Invalid measurements")
    return rows, vals


def table(vals, target):
    tex = [
        r"\begin{table}[t]",
        r"\caption{Mean Mel-SSIM ($S$), scaled Mel-KL ($K$) and absolute RMS error ($L$, dB) on 280 clips. $P$ counts clips above full scale. Bold and underline mark the best and next distinct values within each three-row block.}",
        r"\label{tab:paired}\centering\small",
        r"\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}lrrrr@{}}\toprule",
        r"Method & $S\ (\uparrow)$ & $K\ (\downarrow)$ & $L\ (\downarrow)$ & $P\ (\downarrow)$\\\midrule",
    ]
    for block in GROUPS:
        means = np.array(
            [np.r_[vals[k][:, :3].mean(0), (vals[k][:, 3] > 1).sum()] for k in block]
        )
        order = [sorted(set(c), reverse=i == 0) for i, c in enumerate(means.T)]
        if len(block) > 1:
            tex.append(r"\midrule")
        for arm, row in zip(block, means):
            cells = [LABELS[arm]]
            for j, v in enumerate(row):
                txt = format(v, ".4f" if j < 3 else ".0f")
                rank = order[j].index(v)
                if len(block) > 1 and rank < 2:
                    txt = ("\\best{" if rank == 0 else "\\second{") + txt + "}"
                cells.append(txt)
            tex.append(" & ".join(cells) + r"\\")
    tex += [r"\bottomrule\end{tabular*}", r"\end{table}"]
    target.write_text("\n".join(tex) + "\n")


def effects(rows, vals):
    ids = np.array([r["source_id"] for r in rows])
    sources = sorted(set(ids))
    idx = np.random.default_rng(203).integers(0, len(sources), size=(10000, len(sources)))
    output = {}
    for lhs, rhs in COMPARISONS:
        diff = (vals[lhs] - vals[rhs])[:, :3]
        avg = np.array([diff[ids == s].mean(0) for s in sources])
        ci = np.quantile(avg[idx].mean(1), [0.025, 0.975], axis=0)
        output[lhs + " - " + rhs] = {
            m: [float(avg[:, j].mean()), *map(float, ci[:, j])] for j, m in enumerate(KEYS)
        }
    return dict(unit="song", draws=10000, seed=203, intervals=output)


def paired(results, target):
    fig, axes = plt.subplots(1, 3, figsize=(4.8, 1.51))
    contrasts = [
        ("v3_eq_m2", "v3"),
        ("v4_eq_m2", "v4"),
        ("v3_eq_m2_half", "v3"),
        ("v4_eq_m2_half", "v4"),
    ]
    for j, ax in enumerate(axes):
        ax.set_title(
            ["Mel-SSIM ↑", "Mel-KL × 1,000 ↓", "RMS error (dB) ↓"][j], fontsize=7.1, pad=5
        )
        ax.axvline(0, ls="--", c="#607285", lw=0.85, zorder=-1)
        ax.axhline(1.5, c="#d9e0e8", lw=0.5, zorder=-1)
        for h, (lhs, rhs) in enumerate(contrasts):
            mu, lo, hi = results["intervals"][lhs + " - " + rhs][KEYS[j]]
            color = GREEN if rhs == "v3" else BLUE
            ax.plot([lo, hi], [3 - h] * 2, color=color, lw=1.4, marker="|", ms=4)
            ax.scatter(mu, 3 - h, s=21, c=color, zorder=5, marker="D", lw=0.55, edgecolor="white")
        ax.set_ylim(-0.56, 3.56)
        ax.margins(x=0.13)
        ax.set_yticks(
            [3, 2, 1, 0], ["V3 full", "V4 full", "V3 half", "V4 half"] if j == 0 else [""] * 4
        )
        ax.tick_params(axis="y", length=0, pad=3, labelsize=7.3)
        ax.tick_params(axis="x", length=2, pad=2, labelsize=6.6)
        ax.spines[["right", "top", "left"]].set_visible(False)
        ax.locator_params(axis="x", nbins=3)
        ax.grid(axis="x", color="#dde4eb", lw=0.36)
    fig.subplots_adjust(left=0.122, right=0.979, bottom=0.16, top=0.827, wspace=0.26)
    fig.savefig(target, metadata={"CreationDate": None})
    plt.close(fig)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--audio", type=Path, required=True)
    p.add_argument("--csv", type=Path, required=True)
    p.add_argument("--paper", type=Path, default=ROOT / "docs/report_sc203")
    args = p.parse_args()
    folder = args.paper
    rows, vals = read_panel(args.csv)
    spectra(args.audio, folder / "figures/signals.pdf")
    table(vals, folder / "tables/paired.tex")
    results = effects(rows, vals)
    paired(results, folder / "figures/paired.pdf")
    print(json.dumps(results, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
