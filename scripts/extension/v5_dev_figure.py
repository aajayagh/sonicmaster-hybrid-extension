"""Rebuild the Week 05 Dev/gamma figure from the frozen tables and checkpoint."""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[2]
EXT = ROOT / "artifacts/10_extension"


def main():
    a0 = json.loads((EXT / "v4/matched_dev_recheck/summary.json").read_text())[
        "groups"
    ]["all"]["systems"]["A0"]
    models = [("A0", a0, "#D97706", "o")]
    for name, fn, color, marker in [
        ("Base-CTF", "v5/matched_dev_v5_base_ctf", "#A93B45", "s"),
        ("V4-8 A1", "v4/matched_dev_v4_8_a1_deadzone", "#307B8E", "^"),
        ("V5 v1", "v5/matched_dev_v5_blind_route", "#778396", "o"),
        ("V5 v2", "v5/matched_dev_v5_blind_route_v2", "#7862A3", "D"),
        ("V5 v3", "v5/matched_dev_v5_blind_route_v3", "#25634F", "P"),
    ]:
        scores = json.loads((EXT / fn / "summary.json").read_text())["groups"]["all"]
        models.append((name, scores, color, marker))
    ckpt = torch.load(
        EXT / "v5/v5_blind_route_v3/out/v5_blind_route_v3/best.pt",
        map_location="cpu",
        weights_only=True,
    )
    gamma = (0.90 * ckpt["model"]["gamma_band_logits"].sigmoid()).numpy()
    if gamma.shape != (24,):
        raise ValueError("Expected the frozen 24-band ceiling")
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.axisbelow": True,
            "axes.labelcolor": "#182633",
        }
    )
    fig, (a, b) = plt.subplots(
        1,
        2,
        figsize=(10.6, 3.8),
        layout="constrained",
        gridspec_kw={"width_ratios": [1, 1.17]},
    )
    for name, scores, color, marker in models:
        a.scatter(
            scores["ssim"],
            scores["pq"],
            s=70,
            c=color,
            marker=marker,
            edgecolors="white",
            linewidths=0.8,
            label=name,
            zorder=3,
        )
    a.set(xlabel="Mel-SSIM", ylabel="Audiobox PQ", xlim=(0.59, 0.85), ylim=(7.22, 7.70))
    a.set_title(
        "A   Restoration quality on Dev 280",
        loc="left",
        fontsize=11.5,
        fontweight="bold",
    )
    a.grid(color="#DAE1E6", linewidth=0.6)
    a.legend(
        loc="lower left",
        ncol=2,
        fontsize=9,
        frameon=True,
        facecolor="white",
        edgecolor="#DAE1E6",
    )
    band = np.arange(1, 25)
    b.bar(band, gamma, width=0.78, color=["#4E7492"] * 22 + ["#AE5E37"] * 2)
    b.set(
        xlabel="Frequency band (low to high)",
        ylabel="Learned amplitude ceiling",
        ylim=(0, 0.9),
        xlim=(0.2, 25),
        xticks=[1, 4, 8, 12, 16, 20, 24],
    )
    b.set_title(
        "B   Teacher amplitude ceiling in frozen v3",
        loc="left",
        fontsize=11.5,
        fontweight="bold",
    )
    b.grid(axis="y", color="#DAE1E6", linewidth=0.6)
    b.annotate(
        f"B23 / B24\n{gamma[22]:.3f} / {gamma[23]:.3f}",
        xy=(23.55, 0.22),
        xytext=(23.3, 0.40),
        ha="center",
        va="center",
        fontsize=9,
        color="#783916",
        arrowprops=dict(arrowstyle="-", color="#783916", lw=0.9),
        bbox=dict(facecolor="white", edgecolor="none", pad=1.4),
    )
    fig.savefig(
        ROOT / "docs/sc203_week05_figures/fig2_dev280_results.png",
        dpi=180,
        facecolor="white",
    )
    plt.close(fig)


if __name__ == "__main__":
    main()
