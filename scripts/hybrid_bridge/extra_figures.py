"""Additional paired results in the paper. Use only a complete rebuilt panel."""

from pathlib import Path
import argparse
import json
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
import numpy as np

from .expanded_report import BLIND, LABELLED, PHASE, NAMES, ARMS, MODES, METRICS
from .assets import ROOT


def table(report, path):
    means = {r["method"]: r for r in report["means"]}
    lines = [
        r"\begin{table}[!t]",
        r"\caption{Additional results on the same 280 clips. For each version, we measure the original signal, full-strength \eqm{} and half strength. Columns follow Table~\ref{tab:paired}. The last two restorers use degradation labels.}",
        r"\label{tab:more}\centering\small",
        r"\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}llrrrr@{}}\toprule",
        r"Version & Setting & $S\ (\uparrow)$ & $K\ (\downarrow)$ & $L$ (dB) $\downarrow$ & $P\ (\downarrow)$\\\midrule",
    ]
    for idx, name in enumerate(("A0", *PHASE, *LABELLED)):
        if idx:
            lines.append(r"\midrule")
        for suffix, mode in zip(MODES, ("Original", "Full", "Half"), strict=True):
            row = means[name + suffix]
            cells = [
                NAMES[name] if not suffix else "",
                mode,
                *(f"{row[k]:.4f}" for k in METRICS),
                str(row["peaks"]),
            ]
            lines.append(" & ".join(cells) + r"\\")
    lines.extend([r"\bottomrule\end{tabular*}", r"\end{table}"])
    path.write_text("\n".join(lines) + "\n")


def figure(report, path):
    data = report["effects"]
    fig, axes = plt.subplots(1, 3, figsize=(4.82, 2.38))
    parents = (*BLIND, *LABELLED)
    positions = np.arange(len(parents))[::-1]
    for i, (ax, metric, title) in enumerate(
        zip(axes, METRICS, ["Mel-SSIM ↑", "Mel-KL × 1,000 ↓", "RMS error (dB) ↓"], strict=True)
    ):
        ax.set_title(title, fontsize=7.4, pad=5, color="#193455")
        ax.axvline(0, linestyle="--", lw=0.75, zorder=-1, color="#586874")
        ax.axhline(1.5, lw=0.55, color="#8b9ca2")
        for j, (suffix, title, color, m) in enumerate(
            [
                ("_eq_m2", "Full strength", "#a7461b", "D"),
                ("_eq_m2_half", "Half strength", "#006d63", "o"),
            ]
        ):
            points = np.array(
                [data[parent + suffix]["intervals"][metric] for parent in parents]
            )
            mu, lo, hi = points.T
            ax.errorbar(
                mu,
                positions + (0.17 if j == 0 else -0.17),
                xerr=[mu - lo, hi - mu],
                label=title,
                fmt=m,
                markersize=3.6,
                markeredgecolor="white",
                markeredgewidth=0.45,
                elinewidth=1.15,
                capsize=1.8,
                color=color,
            )
        ax.set_yticks(positions, [NAMES[k] for k in parents] if i == 0 else [""] * len(parents))
        ax.set_ylim(-0.64, 6.64)
        ax.xaxis.set_major_locator(MaxNLocator(nbins=3, steps=[1, 2, 2.5, 5, 10]))
        ax.tick_params(axis="x", labelsize=6.8, length=2, pad=3, colors="#193455")
        ax.tick_params(axis="y", labelsize=7.1, length=0, pad=4, colors="#193455")
        ax.spines[["left", "right", "top"]].set_visible(False)
        ax.spines["bottom"].set_color("#8b9ca2")
        ax.spines["bottom"].set_linewidth(0.6)
        ax.margins(x=0.08)
    fig.legend(
        *axes[0].get_legend_handles_labels(),
        loc="lower center",
        ncol=2,
        frameon=False,
        fontsize=7.4,
        handlelength=1.3,
        bbox_to_anchor=(0.54, -0.012),
    )
    fig.subplots_adjust(left=0.165, right=0.98, top=0.88, bottom=0.205, wspace=0.23)
    fig.savefig(path, metadata={"CreationDate": None})
    plt.close(fig)


def paper_assets(data, folder):
    if (data["observations"], data["songs"], data["clips"]) != (7560, 40, 280) or {
        r["method"] for r in data["means"]
    } != set(ARMS):
        raise ValueError("Incomplete expansion")
    table(data, folder / "tables/more.tex")
    figure(data, folder / "figures/versions.pdf")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--summary", type=Path, required=True)
    p.add_argument("--paper", type=Path, default=ROOT / "docs/report_sc203")
    a = p.parse_args()
    paper_assets(json.loads(a.summary.read_text()), a.paper)
