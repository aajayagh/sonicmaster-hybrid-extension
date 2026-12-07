"""Check the available candidate training split against the historical benchmark."""
import csv
import json
from collections import Counter

from audit import OUT, ROOT, save


def main():
    coverage = ROOT / "artifacts/neural_codec_bypass/pilot"
    previous = json.loads((coverage / "split_audit.json").read_text())
    candidates = json.loads((coverage / "manifest.json").read_text())
    with (OUT / "inputs_manifest.csv").open(encoding="utf-8-sig") as stream:
        historical = {r["source_id"] for r in csv.DictReader(stream)}
    train = {r["source_id"] for r in candidates if r["split"] == "train"}
    val = {r["source_id"] for r in candidates if r["split"] == "validation"}
    overlap = {"train_validation": sorted(train & val), "candidate_historical": sorted((train | val) & historical)}
    assert not any(overlap.values())
    save("candidate_split_audit.json", {
        "provenance": "artifacts/neural_codec_bypass/pilot/manifest.json",
        "candidate_rows": dict(Counter(r["split"] for r in candidates)),
        "candidate_sources": {"train": len(train), "validation": len(val)},
        "official_historical_sources": len(historical),
        "source_overlap": overlap,
        "prior_clean_content_audit": previous,
        "new_independent_holdout": None,
    })


if __name__ == "__main__":
    main()
