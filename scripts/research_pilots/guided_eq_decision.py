"""Apply the X-band Dev criteria to the matched full-chain scores."""
import json

import numpy as np

from guided_eq_dev import OUT


def main():
    groups = json.loads((OUT / "summary.json").read_text())
    metrics = groups["xband"]
    pq = {}
    fad = {}
    manifest = {r["id"]:r["source"] for r in json.loads((OUT / "manifest.json").read_text())}
    for suffix in ("", "_simple"):
        path = OUT / f"pq{suffix}.json"
        if path.is_file():
            record = json.loads(path.read_text())
            ref = record["per_clip"]["A1"]
            for arm, vals in record["per_clip"].items():
                if arm == "A1":
                    continue
                per_source = {}
                for sid, a, b in zip(record["ids"],vals,ref):
                    per_source.setdefault(manifest[sid],[]).append(a-b)
                diffs = np.array([np.mean(v) for v in per_source.values()])
                draws = np.random.default_rng(20261122).choice(diffs,(2000,len(diffs))).mean(axis=1)
                pq[arm] = {"delta": float(diffs.mean()), "ci95": np.quantile(draws,[.025,.975]).tolist()}
    for suffix in ("_matched", "_matched_cuda"):
        path = OUT / f"fad_clap{suffix}.json"
        if path.is_file():
            values = json.loads(path.read_text())["fad"]
            fad.update({arm: value/values["A1"] for arm,value in values.items() if arm != "A1"})
    decisions = {}
    for method in ("F0","F1","F2","P0","P1","P2"):
        delta = metrics["source_paired_deltas"][f"{method}-A1"]
        kl = metrics["means"][method]["kl1000"]/metrics["means"]["A1"]["kl1000"]
        pq_gate = pq[method]["ci95"][0] >= -.05 if method in pq else None
        fad_gate = fad[method] <= 1.10 if method in fad else None
        cosine = delta["cosine_abs_error_after"]
        decisions[method] = dict(kl_ratio=kl, kl_pass=kl<=1.10, fad_ratio=fad.get(method),
                                 fad_pass=fad_gate, pq_delta=pq.get(method), pq_pass=pq_gate,
                                 endpoint=cosine, dev_endpoint_excludes_zero=cosine["ci95"][1]<0)
    rows = [json.loads((OUT / sid / "scores.json").read_text()) for sid in manifest]
    runtime = {name: np.quantile([r["scores"][name]["render_post_seconds"] for r in rows], [.5,.95]).tolist()
               for name in ("P1","P2")}
    runtime["joint_fit"] = np.quantile([r["joint_fit_seconds"] for r in rows], [.5,.95]).tolist()
    (OUT / "dev_decision.json").write_text(json.dumps(dict(arms=decisions, runtime_p50_p95=runtime,
        split="exploratory Dev", independent_holdout_evaluated=False), indent=2))
    print({arm:[v["dev_endpoint_excludes_zero"],v["kl_pass"],v["fad_pass"],v["pq_pass"]]
           for arm,v in decisions.items()}, runtime)


if __name__ == "__main__":
    main()


