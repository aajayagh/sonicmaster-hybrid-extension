"""Stage T4's fixed, released A0 reference on an idle CPU. No candidate or decision."""
from pathlib import Path
import csv
import time
import soundfile as sf

from .worker import ENV, IN, N, OUT, P, install, read, save, score, sha, verify


def indexed_manifest():
    lock = read(Path("blind_lock.json"))
    assert lock["val_manifest_sha256"] == P["val_manifest"]
    blind, = [p for p in IN.rglob("a0_manifest.csv") if sha(p) == lock["manifest_sha256"]]
    with blind.open(encoding="utf-8") as f:
        listing = list(csv.DictReader(f))
    index = {r["sample_id"]: r for r in listing}
    assert len(index) == len(listing) == lock["n_files"]
    return blind, index


def inputs(rows):
    blind, index = indexed_manifest()
    paths = {}
    for row in rows:
        sid = row["sample_id"]
        b = index[sid]
        assert (b["input_sha256"], b["source_id"], b["prompt"]) == (
            row["input_sha256"], row["source_id"], ENV["blind"]["prompt"])
        a = blind.parent / b["path"]
        info = sf.info(a)
        assert sha(a) == b["sha256"]
        assert (info.samplerate, info.channels, info.frames, info.subtype) == (44100, 2, N, "PCM_16")
        paths[sid] = {"A0_blind": a}
    return paths, sha(blind)


def main():
    started = time.monotonic()
    versions = install()
    rows, ref, _, assets, _ = verify()
    paths, manifest = inputs(rows)
    out = OUT / "blindref"
    score(rows, ref, paths, ["A0_blind"], assets, out, True)
    assert read(out / "pq.json")["ids"] == [r["sample_id"] for r in rows]
    save(out / "receipt.json", dict(
        scope="A0 blind reference only; hold until T4", arms=["A0_blind"],
        sources=len({r["source_id"] for r in rows}), clips=len(paths),
        versions=versions, seconds=time.monotonic()-started, manifest=manifest,
        protocol=sha(Path("env.json")), build=read(Path("build.json")),
        scores={p.name:sha(p) for p in out.iterdir() if p.is_file()}))


if __name__ == "__main__":
    main()
