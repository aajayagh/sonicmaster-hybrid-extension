"""Make Table 4 and the paired effect plot from the 33- or 35-condition run."""

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import MaxNLocator

from .cross_report import ALL, PRIMARY, TREATMENT_ORDER
from .cross_score import PARENTS
from .evaluate import METRICS
from .expanded_report import require
from .wrp_report import METHODS, NEW, ORDER


def check(report):
    wrp = report["observations"] == 9800
    counts = (9800, 560) if wrp else (9240, 1680)
    methods = METHODS if wrp else ALL
    primary = {**PRIMARY, **NEW} if wrp else PRIMARY
    require(
        (report["clips"], report["songs"], report["observations"], report["new_observations"])
        == (280, 40, *counts)
        and len(report["means"]) == len(methods)
        and set(methods) == {m["method"] for m in report["means"]}
        and all(
            k in report["effects"] and report["effects"][k]["parent"] == p
            for k, (p, _) in primary.items()
        ),
        "Wrong cohort or method set",
    )
    return ORDER if wrp else TREATMENT_ORDER


def table(report, path):
    order = check(report)
    number = "Five" if len(order) == 5 else "Four"
    data = {m["method"]: m for m in report["means"]}
    lines = [
        r"\begin{table}[!t]",
        r"\caption{"
        + number
        + r" treatments of each restoration on the same 280 clips. The original and \eqm{} rows repeat Table~\ref{tab:paired} for comparison. $P$ counts clips above full scale.}",
        r"\label{tab:four}\centering\small",
        r"\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}llrrrr@{}}\toprule",
        r"Base & Treatment & $S\ (\uparrow)$ & $K\ (\downarrow)$ & $L$ (dB) $\downarrow$ & $P\ (\downarrow)$\\\midrule",
    ]
    for p in PARENTS:
        if p == "v4":
            lines.append(r"\midrule")
        for setting in ("", *order):
            key = p + ("_" + setting.lower() if setting else "")
            row = data[key]
            treatment = (
                r"\texttt{" + setting.replace("_", r"\_") + "}" if setting else "Original"
            )
            cells = [
                p.upper() if not setting else "",
                treatment,
                *(f"{row[k]:.4f}" for k in METRICS),
                str(row["peaks"]),
            ]
            lines.append(" & ".join(cells) + r"\\")
    lines.extend([r"\bottomrule\end{tabular*}", r"\end{table}"])
    path.write_text("\n".join(lines) + "\n")


def figure(report, path):
    order = check(report)
    n = len(order)
    effects = report["effects"]
    fig, axes = plt.subplots(1, 3, figsize=(4.83, 1.76 + 0.29 * (n - 4)))
    y = np.arange(n)[::-1]
    ink = "#183455"
    for i, (ax, m, title) in enumerate(
        zip(axes, METRICS, ("Mel-SSIM ↑", "Mel-KL × 1,000 ↓", "RMS error (dB) ↓"), strict=True)
    ):
        ax.set_title(title, fontsize=7.2, pad=5, color=ink)
        ax.axvline(0, ls="--", lw=0.7, color="#5c717e", zorder=0)
        for h in np.arange(n - 1) + 0.5:
            ax.axhline(h, color="#e0e8e7", lw=0.5, zorder=-1)
        for parent, shift, marker, color in (
            ("v3", 0.14, "o", "#006961"),
            ("v4", -0.14, "D", "#a94718"),
        ):
            mu, lo, hi = np.array(
                [effects[parent + "_" + q.lower()]["intervals"][m] for q in order]
            ).T
            ax.errorbar(
                mu,
                y + shift,
                xerr=[mu - lo, hi - mu],
                fmt=marker,
                color=color,
                elinewidth=1.1,
                capsize=1.4,
                markersize=3.7,
                markeredgewidth=0.45,
                markeredgecolor="white",
                label=parent.upper(),
            )
        ax.set_yticks(y, order if i == 0 else ("",) * n)
        ax.set_ylim(-0.50, n - 0.50)
        ax.xaxis.set_major_locator(MaxNLocator(nbins=3, steps=[1, 2, 2.5, 5, 10]))
        ax.tick_params(axis="x", labelsize=6.5, length=2, pad=3, colors=ink)
        ax.tick_params(axis="y", labelsize=6.9, length=0, pad=4, colors=ink)
        ax.spines[["left", "right", "top"]].set_visible(False)
        ax.spines["bottom"].set_color("#98aaaf")
        ax.spines["bottom"].set_linewidth(0.6)
        ax.margins(x=0.1)
    fig.legend(
        *axes[0].get_legend_handles_labels(),
        loc="lower center",
        ncol=2,
        bbox_to_anchor=(0.55, -0.035),
        fontsize=7.2,
        frameon=False,
        handlelength=1.4,
    )
    fig.subplots_adjust(left=0.224, right=0.984, top=0.845, bottom=0.264, wspace=0.27)
    fig.savefig(path, metadata={"CreationDate": None})
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--summary", type=Path, required=True)
    parser.add_argument("--paper", type=Path, required=True)
    a = parser.parse_args()
    report = json.loads(a.summary.read_text())
    table(report, a.paper / "tables/four.tex")
    figure(report, a.paper / "figures/four.pdf")
