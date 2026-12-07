"""Build the source-disjoint manifest from the official cached parquet files."""
import argparse
import hashlib
import io
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "artifacts/neural_codec_bypass/pilot"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def pcm_hash(raw):
    y, rate = sf.read(io.BytesIO(raw), dtype="int32", always_2d=True)
    if y.shape == (1323000, 1):
        y = np.repeat(y, 2, axis=1)
    assert rate == 44100 and y.shape == (1323000, 2), (rate, y.shape)
    return digest(y.astype("<i4", copy=False).tobytes())


def write(name, value):
    dest = OUT / name
    pending = dest.with_suffix(".part")
    pending.write_text(json.dumps(value, indent=2, ensure_ascii=False), encoding="utf8")
    pending.replace(dest)


def prepare(paths):
    test = [json.loads(l) for l in (ROOT/"artifacts/14_run7000/manifest7000.jsonl").open(encoding="utf8")]
    test_sources = {str(r["source_id"]) for r in test}
    assert len(test_sources) == 1000
    sources = defaultdict(list)
    clean_test = {}
    for path in ROOT.glob("artifacts/14_run7000/**/audio/*_clean.wav"):
        source = path.stem.removesuffix("_clean")
        if source in test_sources:
            clean_test.setdefault(source, path)
    hash_test = set()
    for path in clean_test.values():
        hash_test.add(pcm_hash(path.read_bytes()))
    flac_test = {}
    wav_test = {}
    receipts = list(ROOT.glob("artifacts/14_run7000/autopilot/jobs/*/stage/stage_manifest.json"))
    receipts.extend((OUT/"test_receipts").glob("*.json"))
    for receipt in receipts:
        for a in json.loads(receipt.read_text(encoding="utf8"))["assets"]:
            sid = str(a["sample_id"])
            if a["branch"] == "clean" and sid in test_sources:
                if a.get("flac_sha256"):
                    flac_test[sid] = a["flac_sha256"]
                wav_test[sid] = a["sha256"]
    for path in paths:
        table = pq.ParquetFile(path)
        for i, batch in enumerate(table.iter_batches(batch_size=1, columns=["id","meta"])):
            row = batch.to_pylist()[0]
            meta = json.loads(row["meta"])
            if meta["split"] == "train":
                sources[str(meta["source_id"])].append((path,i,meta,row["id"]))
    assert not (set(sources) & test_sources)
    rng = random.Random(20261120)
    groups = defaultdict(list)
    for source, choices in sorted(sources.items()):
        path,i,meta,sid = rng.choice(choices)
        groups[(meta["vocalinstrumental"],tuple(meta["degradations"]))].append((source,path,i,meta,sid))
    for group in groups.values():
        rng.shuffle(group)
    chosen = []
    while len(chosen) < min(100,len(sources)):
        for group in groups.values():
            if group and len(chosen) < 100:
                chosen.append(group.pop())
    validation = set(range(4,len(chosen),5))
    locations = defaultdict(dict)
    for k,(_,path,i,_,_) in enumerate(chosen):
        locations[path][i] = k
    records = {}
    for path, selected in locations.items():
        for i,batch in enumerate(pq.ParquetFile(path).iter_batches(batch_size=1, columns=["id","input_flac","gt_flac"])):
            if i not in selected:
                continue
            k = selected[i]
            source,_,_,meta,sid = chosen[k]
            row = batch.to_pylist()[0]
            assert row["id"] == sid
            y_hash = pcm_hash(row["gt_flac"])
            assert y_hash not in hash_test and digest(row["gt_flac"]) not in flac_test.values(), sid
            buf = io.BytesIO()
            wave, rate = sf.read(io.BytesIO(row["gt_flac"]), dtype="float64", always_2d=True)
            if wave.shape[1] == 1:
                wave = np.repeat(wave, 2, axis=1)
            sf.write(buf,wave,rate,format="WAV",subtype="PCM_16")
            assert digest(buf.getvalue()) not in wav_test.values(), sid
            row_out = OUT/"pairs"
            row_out.mkdir(exist_ok=True)
            for field,label in [("input_flac","x"),("gt_flac","y")]:
                (row_out/f"{sid}_{label}.flac").write_bytes(row[field])
            records[k] = dict(id=sid,source_id=source,split="validation" if k in validation else "train",
                              degradation=meta["degradations_specifics"],vocal=meta["vocalinstrumental"],
                              prompt=meta["prompt"], x_sha256=digest(row["input_flac"]),
                              y_sha256=digest(row["gt_flac"]), y_pcm_sha256=y_hash,
                              frames=1323000, rate=44100)
    rows = [records[i] for i in range(len(chosen))]
    assert len({r["y_pcm_sha256"] for r in rows}) == len(rows)
    write("manifest.json", rows)
    write("split_audit.json",dict(train_candidates=len(sources), splits=dict(Counter(r["split"] for r in rows)),
          test_source_count=len(test_sources), test_pcm_hash_sources=len(clean_test), stage_wav_hash_sources=len(wav_test), stage_flac_hash_sources=len(flac_test),
          source_overlap=0, observed_hash_overlap=0, missing_test_hash_sources=sorted(test_sources-set(clean_test)-set(wav_test))))
    print(len(rows), len(clean_test), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("parquets", nargs="+", type=Path)
    prepare(parser.parse_args().parquets)
