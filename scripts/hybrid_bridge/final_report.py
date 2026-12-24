"""Rebuild the SC203 Final Test tables and paired figure from the public scores."""

import argparse
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "docs/integration/final_test"
METHODS = {
    "input": "Input",
    "A0": "SonicMaster A0",
    "v3": "V3 Blind",
    "v4": "V4-8 A1",
    "v4_d032_b_noeq_reflect": "V4 + D032 B",
    "v4_d032_c_noeq_reflect": "V4 + D032 C",
    "v5_b": "V5 B",
}
GROUPS = {"overall": 1700, "single": 950, "double": 500, "triple": 250}
METRICS = {"ssim": "up", "kl1000": "down", "pq": "up", "fad_clap": "down"}


def rows(filename):
    with (DATA / filename).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def vae_controls():
    """Load only the supplemental PCM16 reconstruction, never a replacement A0."""
    path = ROOT / "docs/report_sc203/analysis/vae-roundtrip.csv"
    with path.open(encoding="utf-8", newline="") as stream:
        controls = list(csv.DictReader(stream))
    if len(controls) != len(GROUPS) or {r["group"] for r in controls} != set(GROUPS):
        raise ValueError("Expected one VAE control for each group")
    if any(r["method"] != "vae" for r in controls):
        raise ValueError("Unexpected method in VAE controls")
    return {r["group"]: r for r in controls}


def table():
    # FAD is a distributional score. Read each pooled estimate directly.
    records = rows("Four-Metrics.csv")
    scores = {(r["group"], r["method"]): r for r in records}
    if len(scores) != len(records) or set(scores) != {
        (g, m) for g in GROUPS for m in METHODS
    }:
        raise ValueError("Expected one result per group and system")
    vae = vae_controls()
    display = {"input": METHODS["input"], "vae": "VAE round trip"}
    display.update(METHODS)
    lines = [
        r"\begin{table}[!htb]",
        r"\caption{Final Test on 50 MUSDB18-HQ songs. Input and VAE round trip "
        r"are controls. The VAE control was added after testing and uses 16-bit PCM. "
        r"Bold and underline mark the best and second-best of the six restorers. "
        r"Mel-KL uses the clean reference first.}",
        r"\label{tab:final}\centering\small",
        r"\setlength{\tabcolsep}{2pt}",
        r"\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}llrrrr@{}}\toprule",
        r"Group & System & \shortstack[r]{Mel-SSIM\\$\uparrow$} & "
        r"\shortstack[r]{Mel-KL\\$\times 1{,}000\downarrow$} & "
        r"\shortstack[r]{Production\\quality $\uparrow$} & "
        r"\shortstack[r]{FAD-CLAP\\$\downarrow$}\\",
    ]
    for group, n in GROUPS.items():
        lines.append(r"\midrule")
        rank = {}
        for key, direction in METRICS.items():
            rank[key] = sorted(
                tuple(METHODS)[1:],
                key=lambda m: float(scores[group, m][key]),
                reverse=direction == "up",
            )
        for i, (method, name) in enumerate(display.items()):
            record = vae[group] if method == "vae" else scores[group, method]
            if int(record["n"]) != n or int(record["songs"]) != 50:
                raise ValueError(f"Invalid membership in {group} for {method}")
            label = {0: group.title(), 1: f"({n:,})"}.get(i, "")
            cells = [label, name]
            for key in METRICS:
                value = f"{float(record[key]):.6f}"
                if method in rank[key][:2]:
                    style = ("best", "second")[rank[key].index(method)]
                    value = rf"\{style}{{{value}}}"
                cells.append(value)
            lines.append(" & ".join(cells) + r"\\")
    lines.extend([r"\bottomrule\end{tabular*}", r"\end{table}"])
    return "\n".join(lines) + "\n"


def contrast_table():
    """Print signed differences from the unrounded paired results."""
    selected = [
        r
        for r in rows("Paired-Four.csv")
        if r["group"] == "overall" and r["method"] == "v5_b"
    ]
    records = {(r["baseline"], r["metric"]): r for r in selected}
    labels = {
        "ssim": "Mel-SSIM",
        "kl1000": r"Mel-KL $\times 1{,}000$",
        "pq": "PQ",
        "fad_clap": "FAD-CLAP",
    }
    if len(selected) != 8 or set(records) != {
        (b, k) for b in ("v4", "A0") for k in labels
    }:
        raise ValueError("Expected eight V5 B comparisons against V4 and A0")
    lines = [
        r"\begin{table}[!t]",
        r"\caption{Original V5 B minus each baseline on all 1,700 clips. "
        r"Arrows indicate the favorable direction. Intervals use paired song "
        r"resampling without adjustment for multiple comparisons. The last column "
        r"counts songs whose mean favored V5 B. FAD uses the pooled sample.}",
        r"\label{tab:contrasts}\centering\small",
        r"\setlength{\tabcolsep}{2pt}",
        r"\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}llrrr@{}}\toprule",
        r"Baseline & Metric & $\Delta$ & 95\% interval & Songs\\",
    ]
    for baseline, name in (("v4", "V4"), ("A0", "A0")):
        lines.append(r"\midrule")
        for key, label in labels.items():
            row = records[baseline, key]
            if row["direction"] != METRICS[key] or int(row["n"]) != GROUPS["overall"]:
                raise ValueError("Unexpected direction or sample count")
            arrow = r"$\uparrow$" if row["direction"] == "up" else r"$\downarrow$"
            delta, low, high = (
                f"{float(row[k]):+.6f}" for k in ("delta", "ci_low", "ci_high")
            )
            songs = (
                "---"
                if key == "fad_clap"
                else f"{int(row['songs_better'])}/{int(row['songs'])}"
            )
            cells = [
                name if key == "ssim" else "",
                label + r"\," + arrow,
                "$" + delta + "$",
                rf"$[{low},{high}]$",
                songs,
            ]
            lines.append(" & ".join(cells) + r"\\")
    lines.extend([r"\bottomrule\end{tabular*}", r"\end{table}"])
    return "\n".join(lines) + "\n"


def figure(path):
    """Show why the overall PQ contrast hides opposing subgroup changes."""
    from matplotlib.figure import Figure

    paired = {
        (r["group"], r["metric"]): r
        for r in rows("Paired-Four.csv")
        if r["method"] == "v5_b" and r["baseline"] == "v4"
    }
    panels = (
        ("Mel-SSIM ↑", [-0.04, -0.02, 0]),
        ("Mel-KL × 1,000 ↓", [-0.24, -0.12, 0]),
        ("PQ ↑", [-0.04, 0, 0.06]),
        ("FAD-CLAP ↓", [-0.04, -0.02, 0]),
    )
    fig = Figure(figsize=(4.83, 1.55))
    axes = fig.subplots(1, 4)
    fig.subplots_adjust(left=0.126, right=0.979, bottom=0.19, top=0.82, wspace=0.31)
    ink = "#183455"
    for j, (key, (title, ticks)) in enumerate(zip(METRICS, panels, strict=True)):
        ax = axes[j]
        ax.set_title(title, fontsize=7.6, color=ink, pad=6)
        ax.axvline(0, color="#526c7c", linestyle="--", lw=0.7)
        ax.axhline(2.5, color="#bcced2", lw=0.5)
        for i, group in enumerate(GROUPS):
            row = paired[group, key]
            mu, lo, hi = (float(row[k]) for k in ("delta", "ci_low", "ci_high"))
            ax.errorbar(
                mu,
                3 - i,
                xerr=[[mu - lo], [hi - mu]],
                capsize=2,
                fmt="D" if i == 0 else "o",
                ms=3.6,
                color=ink if i == 0 else "#006961",
                lw=1.05,
                mew=0.65,
            )
        ax.set_ylim(-0.5, 3.5)
        ax.set_yticks(range(3, -1, -1), [g.title() for g in GROUPS] if not j else [])
        ax.set_xticks(
            ticks, [f"{t:.2f}".replace("-", "−") if t else "0" for t in ticks]
        )
        lo, hi = ax.get_xlim()
        ax.set_xlim(lo - 0.04 * (hi - lo), hi + 0.06 * (hi - lo))
        ax.tick_params(length=0, labelsize=6.6, pad=3, colors=ink)
        ax.spines[["top", "left", "right"]].set_visible(False)
        ax.spines["bottom"].set(color="#bcced2", linewidth=0.55)
    fig.savefig(
        path, metadata={"CreationDate": None, "Title": "V5 B minus V4 on Final Test"}
    )


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    (out / "final_test.tex").write_text(table(), encoding="utf-8")
    (out / "final_contrasts.tex").write_text(contrast_table(), encoding="utf-8")
    figure(out / "final_test.pdf")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    build(parser.parse_args().out)
