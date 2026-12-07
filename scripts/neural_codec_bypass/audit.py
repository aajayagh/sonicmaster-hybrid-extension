"""Recover Dev and Confirm membership from the actual output receipts."""
import csv
import json
from pathlib import Path
from prepare import write

root = Path("artifacts/10_extension")
with (root/"dev/hybrid_v2/scores_per_sample.csv").open(encoding="utf8") as f:
    dev = {r["sample_id"]:r["source_id"] for r in csv.DictReader(f)}
test = {r["id"]:str(r["source_id"]) for r in map(json.loads,Path(
    "artifacts/14_run7000/manifest7000.jsonl").open(encoding="utf8"))}
dev_sources = set(dev.values())
assert len(dev)==280 and len(dev_sources)==40 and all(test[k]==v for k,v in dev.items())
confirm = {k:v for k,v in test.items() if v not in dev_sources}
assert len(confirm)==6720 and len(set(confirm.values()))==960
split = json.loads((Path("artifacts/neural_codec_bypass/pilot")/"upstream_splits.json").read_text(encoding="utf8"))
assert set(split["dev_sources"]) == dev_sources
assert set(split["confirm_sources"]) == set(confirm.values())
local = {p.stem for p in (root/"confirm/hybrid_v2/out_wav").glob("*.wav")}
write("baseline_provenance.json",dict(pa1_lock=json.loads((root/"lock_v2.json").read_text()),
    dev=dev,confirm_candidate=confirm,confirm_local_outputs=sorted(local),
    listen_final_sources=split["listen_sources"],confirm_prior_exposure="unverified",
    post_filter=dict(decision="stopped below continuation threshold per user",
                     inputs=None,metrics=None,threshold=None,
                     related_but_distinct="outputs/decoded_flow_pilot/protocol.json")))
print(len(dev),len(confirm),len(local))
