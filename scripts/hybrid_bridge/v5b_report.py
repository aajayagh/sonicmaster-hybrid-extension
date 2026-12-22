"""Generate the V5 B Dev table from frozen per-clip scores, without audio."""

import argparse
import csv
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "docs/integration/v5b_dev"
METRICS = ("ssim", "kl1000", "abs_rms_db")
LABELS = {
    "v3": "V3 Blind",
    "v4": "V4-8 A1",
    "v5_b": "V5 B original",
    "v5_b_eq32_db25": r"V5 B + EQ32 25\%",
    "v5_b_eq32_db50": r"V5 B + EQ32 50\%",
    "v5_b_eq32": r"V5 B + EQ32 100\%",
    "v5_b_eq_m2_half": r"V5 B + \texttt{EQ\_M2\_HALF}",
    "v5_b_d032_c_noeq_reflect": "V5 B + D032 C",
    "v5_b_d032_b_noeq_reflect": "V5 B + D032 B",
}
NEW = tuple(m for m in LABELS if m.startswith("v5_b_"))


def rows(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def panel():
    groups = {name: {} for name in LABELS}
    for path, methods in (
        (DATA.parent / "four/paired.csv", ("v3", "v4")),
        (DATA / "original.csv", ("v5_b",)),
        (DATA / "combinations.csv", NEW),
    ):
        for row in rows(path):
            name, clip = row["method"], row["sample_id"]
            if name not in methods:
                if path.parent != DATA:
                    continue
                raise ValueError(f"Unexpected condition in {path}: {name}")
            if clip in groups[name] or row["source_id"] != clip.split("_")[0]:
                raise ValueError(f"Invalid key for {name}: {clip}")
            if name in NEW and (row["parent"], row["controller"]) != (
                "v5_b", name.removeprefix("v5_b_").upper()
            ):
                raise ValueError(f"Incorrect processing chain for {name}")
            values = [float(row[k]) for k in (*METRICS, "above_full_scale")]
            if not np.isfinite(values).all() or (float(row["peak"]) > 1) != (values[3] > 0):
                raise ValueError(f"Invalid scores for {name}: {clip}")
            groups[name][clip] = values
    songs = sorted({c.split("_")[0] for c in groups["v5_b"]})
    ids = [f"{s}_deg{i}" for s in songs for i in range(1, 8)]
    if len(songs) != 40 or any(set(g) != set(ids) for g in groups.values()):
        raise ValueError("Expected seven clips per song from the same 40 songs")
    return {m: np.array([g[c] for c in ids]) for m, g in groups.items()}


def build(out):
    data = panel()
    lines = [
        r"\begin{table}[!t]",
        r"\caption{V5 B on the same 280 Dev clips. "
        r"$S$ is Mel-SSIM, $K$ is Mel-KL scaled by 1,000 and $L$ is absolute RMS "
        r"level error. $P$ counts clips with a float sample outside $[-1,1]$. "
        r"Bold marks the best score per column within V5~B.}",
        r"\label{tab:v5dev}\centering\small",
        r"\setlength{\tabcolsep}{2pt}",
        r"\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}lrrrr@{}}\toprule",
        r"System & $S\,\uparrow$ & $K\,\downarrow$ & $L$ (dB) $\downarrow$ & $P\,\downarrow$\\",
        r"\midrule",
    ]
    scores = {m: (*v[:, :3].mean(0), np.count_nonzero(v[:, 3])) for m, v in data.items()}
    v5 = ("v5_b", *NEW)
    best = [op(scores[m][i] for m in v5) for i, op in enumerate((max, min, min, min))]
    for name, label in LABELS.items():
        if name == "v5_b":
            lines.append(r"\midrule")
        cells = [label]
        for i, value in enumerate(scores[name]):
            text = f"{value:.6f}" if i < 3 else str(value)
            cells.append(r"\best{" + text + "}" if name in v5 and value == best[i] else text)
        lines.append(" & ".join(cells) + r"\\")
    lines.extend([r"\bottomrule\end{tabular*}", r"\end{table}"])
    out.mkdir(parents=True, exist_ok=True)
    (out / "v5_dev.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    build(parser.parse_args().out)
