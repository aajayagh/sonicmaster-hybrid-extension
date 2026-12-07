"""Summarize paired scores and bootstrap by source for the EQ Dev run."""
import csv
import json

import numpy as np

from guided_eq_dev import OUT


def main():
    for directory in (OUT, OUT / "other_eq", OUT / "limits"):
        files = sorted(file for file in directory.glob("*/scores.json") if file.parent.name != "replay")
        if not files:
            continue
        rows = [json.loads(path.read_text()) for path in files]
        flat = []
        for row in rows:
            for method, variants in row["scores"].items():
                for stage in ("eq", "float", "final", "fir", "biquad"):
                    if stage not in variants:
                        continue
                    scores = variants[stage].copy()
                    scores.update(scores.pop("attribute"))
                    flat.append(dict(id=row["id"],source=row["source"],degradation=row["degradation"],
                                     method=method,stage=stage,**scores))
        fields = list(dict.fromkeys(k for r in flat for k in r))
        with (directory / "paired_metrics.csv").open("w", newline="", encoding="utf8") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(flat)
        results = {}
        for deg in sorted({r["degradation"] for r in flat}):
            by_deg = [r for r in flat if r["degradation"] == deg and r["stage"] == "final"]
            metrics = ["ssim","kl1000", *(k for k in fields if k.endswith("abs_error_after")
                                               and all(k in r for r in by_deg))]
            means = {}
            for method in sorted({r["method"] for r in by_deg}):
                means[method] = {k: float(np.mean([r[k] for r in by_deg if r["method"] == method])) for k in metrics}
            by_id = {(r["id"], r["method"]): r for r in by_deg}
            deltas = {}
            comparisons = [(method,"A1") for method in ("F0","F1","F2","P0","P1","P2") if method in means]
            comparisons += [("P2","P1"),("P2","A0")]
            for method, baseline in comparisons:
                deltas[f"{method}-{baseline}"] = {}
                for k in metrics:
                    sources = {}
                    for r in by_deg:
                        if r["method"] == method:
                            d = r[k] - by_id[r["id"], baseline][k]
                            sources.setdefault(r["source"], []).append(d)
                    v = np.array([np.mean(d) for d in sources.values()])
                    rng = np.random.default_rng(20261122)
                    ci = np.quantile(rng.choice(v, size=(2000,len(v))).mean(axis=1), [.025,.975])
                    deltas[f"{method}-{baseline}"][k] = dict(mean=float(v.mean()), ci95=ci.tolist(),
                                                           negative=int(sum(v<0)), positive=int(sum(v>0)))
            results[deg] = dict(n_clips=len({r["id"] for r in by_deg}), n_sources=len({r["source"] for r in by_deg}),
                                means=means, source_paired_deltas=deltas)
        (directory / "summary.json").write_text(json.dumps(results,indent=2))
        print(directory, {k:v["means"] for k,v in results.items()})


if __name__ == "__main__":
    main()


