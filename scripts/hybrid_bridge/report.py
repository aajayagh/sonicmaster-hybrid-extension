"""Build the paired table, confidence intervals and two figures from verified output."""

import argparse
import csv
import json
from pathlib import Path
from collections import Counter

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import soundfile as sf
from scipy.signal import welch

from .assets import ROOT, sha
from .evaluate import ARMS, cohort

BLUE, GREEN, RED, INK = "#32669a", "#027469", "#b44e19", "#172b46"
KEYS = ("ssim", "kl1000", "abs_rms_db")
LABELS = {
    "input": "Input",
    "A0": "SonicMaster (A0)",
    "v3": "V3",
    "v4": "V4",
    "d028": "D028 on input",
    "v3_d028": "V3 + D028",
    "v4_d028": "V4 + D028",
    "route_only": "Routing only",
    "hybrid": "Routing + D028",
}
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
    if receipt["sample"] != "1027669_deg1":
        raise ValueError("Use the bundled replay example for Figure 1")
    fig, ax = plt.subplots(figsize=(4.78, 1.45))
    for name, label, color, style in [
        ("input", "Input", "#687480", "--"),
        ("A0", "SonicMaster", RED, "-"),
        ("hybrid", "Routed + D028", GREEN, "-"),
    ]:
        path = audio / (name + ".wav")
        if sha(path.read_bytes()) != receipt["signals"][name]["sha256"]:
            raise ValueError("Audio differs from receipt")
        y, sr = sf.read(path)
        f, power = welch(y, sr, nperseg=8192, axis=0)
        edges = np.geomspace(40, 21000, 100)
        xs, db = [], []
        for lo, hi in zip(edges[:-1], edges[1:]):
            p = power[(f >= lo) & (f < hi)]
            if len(p):
                xs.append(np.sqrt(lo * hi))
                db.append(10 * np.log10(max(float(p.mean()), 1e-15)))
        ax.semilogx(xs, db, style, lw=1.15, color=color, label=label)
    ax.set_xticks(
        [50, 100, 250, 500, 1000, 2000, 4000, 8000, 16000],
        ["50", "100", "250", "500", "1k", "2k", "4k", "8k", "16k Hz"],
    )
    ax.set_xlim(37, 22100)
    ax.set_ylabel("PSD (dB/Hz)", fontsize=7.5, labelpad=1)
    ax.minorticks_off()
    ax.grid(color="#d9e0e8", axis="both", lw=0.38)
    ax.spines[["right", "top"]].set_visible(False)
    ax.tick_params(length=2, pad=2, labelsize=7.2)
    ax.legend(
        ncol=3,
        loc="lower center",
        bbox_to_anchor=(0.5, 0.985),
        frameon=False,
        fontsize=7.4,
        borderaxespad=0,
        handlelength=2.2,
        columnspacing=1.6,
        handletextpad=0.45,
    )
    fig.subplots_adjust(left=0.115, right=0.947, bottom=0.16, top=0.797)
    fig.savefig(target)
    plt.close(fig)


def read_panel(csv_file):
    rows = cohort()
    expected = {r["sample_id"]: r["source_id"] for r in rows}
    data = {}
    with csv_file.open() as f:
        for row in csv.DictReader(f):
            key = row["sample_id"], row["method"]
            if (
                key in data
                or row["source_id"] != expected[key[0]]
                or row["method"] not in ARMS
                or row["route"] not in ("v3_d028", "v4_d028")
            ):
                raise ValueError(key)
            data[key] = row
    if len(data) != len(ARMS) * len(expected):
        raise ValueError("Incomplete panel")
    route = Counter(data[k, "hybrid"]["route"] for k in expected)
    vals = {}
    for arm in ARMS:
        vals[arm] = np.array([[float(data[s, arm][k]) for k in (*KEYS, "peak")] for s in expected])
        if not np.isfinite(vals[arm]).all():
            raise ValueError(arm)
    for i, sid in enumerate(expected):
        k = data[sid, "hybrid"]["route"]
        if not (
            np.array_equal(vals["hybrid"][i], vals[k][i])
            and np.array_equal(vals["route_only"][i], vals[k.split("_")[0]][i])
        ):
            raise ValueError(sid)
    return rows, vals, route


def table(vals, target):
    means = np.array([np.r_[v[:, :3].mean(0), (v[:, 3] > 1).sum()] for v in vals.values()])
    order = [sorted(set(c), reverse=i == 0) for i, c in enumerate(means.T)]
    tex = [
        r"\begin{table}[t]",
        r"\caption{Paired development results on 280 clips. $S$ is Mel-SSIM, $K$ is scaled Mel-KL, $L$ is absolute RMS error in dB and $P$ counts clips with a sample above full scale in magnitude. Bold and underline mark the best and second distinct values.}",
        r"\label{tab:paired}\centering\small",
        r"\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}lrrrr@{}}\toprule",
        r"Method & $S\ (\uparrow)$ & $K\ (\downarrow)$ & $L\ (\downarrow)$ & $P\ (\downarrow)$\\\midrule",
    ]
    for arm, row in zip(vals, means):
        if arm in ("v3", "v3_d028", "route_only"):
            tex.append(r"\addlinespace[2pt]")
        cells = [LABELS[arm]]
        for j, v in enumerate(row):
            txt = format(v, [".4f", ".4f", ".4f", ".0f"][j])
            rank = order[j].index(v)
            if rank < 2:
                txt = ("\\best{" if rank == 0 else "\\second{") + txt + "}"
            cells.append(txt)
        tex.append(" & ".join(cells) + r"\\")
    tex += [r"\bottomrule\end{tabular*}", r"\end{table}"]
    target.write_text("\n".join(tex) + "\n")


def paired(rows, vals, target):
    ids = np.array([r["source_id"] for r in rows])
    sources = sorted(set(ids))
    idx = np.random.default_rng(203).integers(0, len(sources), size=(10000, len(sources)))
    rng = np.random.default_rng(14)
    comparisons = [("route_only", "v3"), ("hybrid", "route_only"), ("hybrid", "v4")]
    summary = {}
    fig, axes = plt.subplots(1, 3, figsize=(4.77, 1.52))
    for c, (lhs, rhs) in enumerate(comparisons):
        diff = (vals[lhs] - vals[rhs])[:, :3]
        avg = np.array([diff[ids == s].mean(axis=0) for s in sources])
        ci = np.quantile(avg[idx].mean(1), [0.025, 0.975], axis=0)
        summary[lhs + " - " + rhs] = {
            m: [*map(float, [avg[:, j].mean(), *ci[:, j]])] for j, m in enumerate(KEYS)
        }
        for j, ax in enumerate(axes):
            h = 2 - c
            col = [BLUE, GREEN, RED][c]
            ax.scatter(
                avg[:, j], h + rng.uniform(-0.18, 0.18, len(avg)), s=6, alpha=0.57, c=col, lw=0
            )
            ax.plot(ci[:, j], [h - 0.29] * 2, color=INK, lw=1.25, solid_capstyle="round")
            ax.scatter(
                avg[:, j].mean(),
                h - 0.29,
                s=11,
                c=INK,
                zorder=5,
                marker="D",
                lw=0.2,
                edgecolor="white",
            )
    for j, ax in enumerate(axes):
        ax.set_title(["Mel-SSIM ↑", "Mel-KL × 1,000 ↓", "RMS error (dB) ↓"][j], fontsize=7.1, pad=4)
        ax.set_ylim(-0.58, 2.45)
        ax.axvline(0, ls="--", c="#8795a5", lw=0.6, zorder=-1)
        ax.set_yticks(
            [2, 1, 0], ["Route − V3", "Final − route", "Final − V4"] if j == 0 else [""] * 3
        )
        ax.tick_params(axis="y", length=0, pad=2, labelsize=7.4)
        ax.tick_params(axis="x", length=2, pad=2, labelsize=6.8)
        ax.spines[["right", "top", "left"]].set_visible(False)
        ax.locator_params(axis="x", nbins=3)
        ax.grid(axis="x", color="#dde4eb", lw=0.36)
    fig.subplots_adjust(left=0.155, right=0.979, bottom=0.162, top=0.83, wspace=0.23)
    fig.savefig(target)
    plt.close(fig)
    return summary


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--audio", type=Path, required=True)
    p.add_argument("--csv", type=Path, required=True)
    p.add_argument("--paper", type=Path, default=ROOT / "docs/report_sc203")
    args = p.parse_args()
    folder = args.paper
    rows, vals, route = read_panel(args.csv)
    spectra(args.audio, folder / "figures/signals.pdf")
    table(vals, folder / "tables/paired.tex")
    ci = paired(rows, vals, folder / "figures/paired.pdf")
    print(json.dumps(dict(counts=route, intervals=ci), indent=2))


if __name__ == "__main__":
    main()
