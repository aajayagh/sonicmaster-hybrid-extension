"""Rebuild Table 5 and paired D032 contrasts from full-clip Dev scores."""

import argparse
import csv
import hashlib
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "docs/integration/d032"
PANEL_SHA = "5d172f1895c1e5c0f1c03c3c8b4379f4835a6321e1f82caa9e09e047d90c1e0f"
PARENTS = ("v3", "v4")
OLD = tuple(f"{p}_d032_{arm}" for p in PARENTS for arm in "cab")
NEW = tuple(m + "_noeq_reflect" for m in OLD)
METRICS = ("ssim", "kl1000", "abs_rms_db")


def panel():
    # The frozen run used CRLF. Git checkouts may have different line endings.
    files = (
        DATA.parent / "four/paired.csv",
        DATA.parent / "wrp/scores.csv",
        DATA / "eq_repeat.csv",
        DATA / "noeq_reflect.csv",
    )
    lines = []
    for path in files:
        part = path.read_text(encoding="utf-8").splitlines()
        if lines and lines[0] != part[0]:
            raise ValueError(f"Unexpected header in {path}")
        lines.extend(part[1:] if lines else part)
    raw = ("\r\n".join(lines) + "\r\n").encode()
    if hashlib.sha256(raw).hexdigest() != PANEL_SHA:
        raise ValueError("The reconstructed panel differs from the frozen Dev run")

    groups = defaultdict(dict)
    for r in csv.DictReader(lines):
        m, clip = r["method"], r["sample_id"]
        if clip in groups[m] or clip.split("_")[0] != r["source_id"]:
            raise ValueError(f"Invalid clip key for {m}: {clip}")
        groups[m][clip] = [float(r[k]) for k in (*METRICS, "above_full_scale")]
    songs = sorted({c.split("_")[0] for c in groups["v3"]})
    ids = [f"{s}_deg{i}" for s in songs for i in range(1, 8)]
    if (
        len(songs) != 40
        or len(groups) != 47
        or any(set(g) != set(ids) for g in groups.values())
    ):
        raise ValueError("Expected the same 40 songs and seven variants per condition")
    return {m: np.array([g[c] for c in ids]) for m, g in groups.items()}


def comparisons(values):
    """Compare each new run to its own restoration and its earlier D032 run."""
    draws = np.random.default_rng(203).integers(0, 40, (10000, 40))
    for m, old in zip(NEW, OLD, strict=True):
        for anchor in (m.split("_")[0], old):
            changes = values[m][:, :3] - values[anchor][:, :3]
            songs = changes.reshape(40, 7, 3).mean(axis=1)
            omit = (songs.sum(axis=0) - songs) / 39
            for i, metric in enumerate(METRICS):
                rep = songs[:, i][draws].mean(axis=1)
                lo, hi = np.percentile(rep, [2.5, 97.5])
                yield dict(
                    method=m,
                    anchor=anchor,
                    metric=metric,
                    delta=songs[:, i].mean(),
                    ci_low=lo,
                    ci_high=hi,
                    omit_min=omit[:, i].min(),
                    omit_max=omit[:, i].max(),
                )


def means(values):
    for m, rows in values.items():
        yield dict(
            method=m,
            n=len(rows),
            **dict(zip(METRICS, rows[:, :3].mean(axis=0), strict=True)),
            peaks=int(np.count_nonzero(rows[:, 3])),
            samples_over=int(rows[:, 3].sum()),
        )


def table(summary):
    rows = {r["method"]: r for r in summary}
    lines = [
        r"\begin{table}[!t]",
        r"\caption{D032 without EQ/M2, with reflected exterior padding. Each row covers the same 280 full clips. $P$ counts clips with a sample above full scale in absolute value. Bold marks the best spectral means across 47 Dev conditions.}",
        r"\label{tab:d032}\centering\small",
        r"\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}llrrrr@{}}\toprule",
        r"Base & Checkpoint & $S\ (\uparrow)$ & $K\ (\downarrow)$ & $L$ (dB) $\downarrow$ & $P\ (\downarrow)$\\\midrule",
    ]
    best_s = max(r["ssim"] for r in summary)
    best_k = min(r["kl1000"] for r in summary)
    for p in PARENTS:
        if p != PARENTS[0]:
            lines.append(r"\midrule")
        for m in [p] + [key for key in NEW if key.startswith(p + "_")]:
            r = rows[m]
            base, arm = (
                (p.upper(), "Original") if m == p else ("", m.split("_")[2].upper())
            )
            s, k = f"{r['ssim']:.6f}", f"{r['kl1000']:.5f}"
            if r["ssim"] == best_s:
                s = r"\best{" + s + "}"
            if r["kl1000"] == best_k:
                k = r"\best{" + k + "}"
            lines.append(
                f"{base} & {arm} & {s} & {k} & {r['abs_rms_db']:.5f} & {r['peaks']}"
                + r"\\"
            )
    lines.extend([r"\bottomrule\end{tabular*}", r"\end{table}"])
    return "\n".join(lines) + "\n"


def figure(contrasts, path):
    """Plot the two matched comparisons on distinct scales."""
    from matplotlib.figure import Figure

    data = {(x["method"], x["anchor"], x["metric"]): x for x in contrasts}
    fig = Figure(figsize=(4.83, 3.52))
    axes = fig.subplots(2, 3)
    fig.subplots_adjust(
        left=0.11, right=0.978, bottom=0.072, top=0.828, hspace=0.625, wspace=0.25
    )
    ink = "#183455"
    columns = ("Mel-SSIM ↑", "Mel-KL × 1,000 ↓", "RMS error (dB) ↓")
    baselines = (
        "earlier D032 with EQ/M2 and repeated edges",
        "original V3 or V4 restoration",
    )
    ticks = (
        ((0, 0.01, 0.02), (-2, -1, 0), (-1.5, -1, -0.5, 0)),
        ((-0.001, 0, 0.001), (-0.03, 0, 0.03), (-0.2, 0, 0.2, 0.4)),
    )
    for i, title in enumerate(baselines):
        fig.text(
            0.005,
            0.875 - i * 0.469,
            "AB"[i] + "   Change from the " + title,
            size=8,
            weight="bold",
            color=ink,
        )
        for j, key in enumerate(METRICS):
            ax = axes[i, j]
            if i == 0:
                ax.set_title(columns[j], fontsize=8, color=ink, pad=24)
            ax.axvline(0, color="#5c717e", linestyle="--", linewidth=0.7, zorder=0)
            ax.axhline(2.5, color="#b9c9ce", linewidth=0.5)
            grid = ticks[i][j]
            ax.set_xticks(grid)
            for y, (m, old) in enumerate(zip(NEW, OLD, strict=True)):
                r = data[m, old if i == 0 else m[:2], key]
                color, marker = ("#006961", "o") if y < 3 else ("#a94718", "D")
                mu = r["delta"]
                ax.errorbar(
                    mu,
                    5 - y,
                    xerr=[[mu - r["ci_low"]], [r["ci_high"] - mu]],
                    fmt=marker,
                    ms=4,
                    color=color,
                    capsize=1.8,
                    linewidth=1.05,
                    markeredgecolor="white",
                    markeredgewidth=0.45,
                )
            ax.set_ylim(-0.5, 5.5)
            ax.set_yticks(
                range(5, -1, -1),
                [f"{m[:2].upper()} + {m[-1].upper()}" for m in OLD] if j == 0 else [],
            )
            ax.tick_params(axis="both", labelsize=7, pad=2, length=0, colors=ink)
            ax.spines[["top", "left", "right"]].set_visible(False)
            ax.spines["bottom"].set(color="#b9c9ce", linewidth=0.5)
            lo, hi = ax.get_xlim()
            pad = (hi - lo) * 0.04
            ax.set_xlim(min(lo, grid[0]) - pad, max(hi, grid[-1]) + pad)
    fig.savefig(
        path,
        metadata={
            "CreationDate": None,
            "Title": "D032 paired differences on SonicMaster Dev",
        },
    )


def build(out):
    values = panel()
    summary = list(means(values))
    out.mkdir(parents=True, exist_ok=True)
    contrasts = list(comparisons(values))
    figure(contrasts, out / "d032.pdf")
    for name, rows in (("means", summary), ("comparisons", contrasts)):
        with (out / (name + ".csv")).open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    (out / "d032.tex").write_text(table(summary), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    build(parser.parse_args().out)
