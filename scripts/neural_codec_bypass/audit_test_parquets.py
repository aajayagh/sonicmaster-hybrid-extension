"""Extend the test-clean audit using pinned local parquet data."""
import io
import json
import sys
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
import soundfile as sf

from prepare import OUT, ROOT, digest, pcm_hash, write


def main(paths):
    audit = json.loads((OUT/"split_audit.json").read_text())
    manifest = json.loads((OUT/"manifest.json").read_text())
    test = {r["id"]:str(r["source_id"]) for r in map(json.loads,(ROOT/
            "artifacts/14_run7000/manifest7000.jsonl").open(encoding="utf8"))}
    remaining = set(audit["missing_test_hash_sources"])
    prior_path = OUT/"additional_test_hashes.json"
    recovered = json.loads(prior_path.read_text()) if prior_path.exists() else {}
    train = {r["y_pcm_sha256"]:r["id"] for r in manifest}
    for path in paths:
        for batch in pq.ParquetFile(path).iter_batches(batch_size=2,columns=["id","gt_flac"]):
            for row in batch.to_pylist():
                source = test.get(row["id"])
                if source not in remaining or source in recovered:
                    continue
                sha = pcm_hash(row["gt_flac"])
                if sha in train:
                    raise ValueError(f"Duplicated clean audio: test {source} and pilot {train[sha]}")
                recovered[source] = dict(sample_id=row["id"],parquet=Path(path).name,pcm_sha256=sha,
                                         flac_sha256=digest(row["gt_flac"]))
    write(prior_path.name,recovered)
    audit["missing_test_hash_sources"] = sorted(remaining-set(recovered))
    audit["additional_parquet_hash_sources"] = len(recovered)
    write("split_audit.json",audit)
    print("Additional:",len(recovered),"Still missing:",len(audit["missing_test_hash_sources"]))


if __name__=="__main__":
    main(sys.argv[1:])
