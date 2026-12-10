"""Lock the source-stratified C2 clean split from official SonicMaster metadata."""

import argparse
import csv
from collections import Counter, defaultdict
from fractions import Fraction
from functools import cache
import hashlib
from itertools import combinations
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import NamedTuple

from scripts.extension.v5_lock_confirm import ROOT, sha256
from scripts.v36.val_manifest import REV, URL

VAL_DIR = ROOT / "artifacts/v36/val"
OUTPUT = ROOT / "artifacts/10_extension/v5/clean_retrain/clean_splits.json"
TRAIN_N, VAL_N = 420, 80
SEED = 20261201


class Profile(NamedTuple):
    single_reverb: int
    multi_reverb: int


def read_catalog(path, audit):
    """Keep train IDs and the val/test degradation labels needed for stratification."""
    if not audit["valid_for_a0"] or (audit["revision"], audit["dataset"]) != (REV, URL):
        raise ValueError("Unexpected C1 metadata registration")
    sources = {split: set() for split in ("train", "val", "test")}
    clips = {"val": {}, "test": {}}
    counts = Counter()
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for line in f:
            digest.update(line)
            if not line.strip():
                continue
            row = json.loads(line)
            split, source = row["split"], str(row["source_id"])
            sources[split].add(source)
            counts[split] += 1
            if split in clips:
                sid = row["id"]
                if sid in clips[split]:
                    raise ValueError("Duplicate official clip: " + sid)
                clips[split][sid] = (source, tuple(row["degradations"]))
    if digest.hexdigest() != audit["metadata_sha256"]:
        raise ValueError("Official metadata differs from the registered SHA-256")
    sizes = {k: len(v) for k, v in sources.items()}
    if (
        sizes != {"train": 23500, "val": 500, "test": 1000}
        or counts != audit["clip_counts"]
    ):
        raise ValueError("Unexpected official source or clip counts")
    return sources, clips


def verify_manifests(official_val, audit):
    """Check the actual C3 join keys for the official CSV and both delivered A0s."""
    manifest = VAL_DIR / "val_manifest.csv"
    pairing = json.loads((VAL_DIR / "prompt_input_pairing.json").read_text())
    registrations = {
        manifest: audit["manifest_sha256"],
        VAL_DIR / "gt_a0_manifest.csv": pairing["original_manifest_sha256"],
        VAL_DIR / "blind_a0_manifest.csv": pairing["blind_manifest_sha256"],
    }
    for path, expected in registrations.items():
        if sha256(path) != expected:
            raise ValueError("Changed C1 manifest: " + path.name)
        with path.open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        roster = {r["sample_id"]: r["source_id"] for r in rows}
        if len(rows) != len(official_val) or roster != {
            k: v[0] for k, v in official_val.items()
        }:
            raise ValueError("C1 sample/source roster differs: " + path.name)
        if path == manifest:
            for row in rows:
                groups = official_val[row["sample_id"]][1]
                if (
                    row["split"] != "val"
                    or tuple(row["degradations"].split(";")) != groups
                    or int(row["num_degradations"]) != len(groups)
                ):
                    raise ValueError(
                        "C1 degradation metadata differs: " + row["sample_id"]
                    )
    return {p.relative_to(ROOT).as_posix(): h for p, h in registrations.items()}


def source_profiles(clips):
    grouped = defaultdict(dict)
    for sid, (source, labels) in clips.items():
        grouped[source][sid] = labels
    profiles = {}
    for source, variants in grouped.items():
        if set(variants) != {f"{source}_deg{i}" for i in range(1, 8)} or Counter(
            map(len, variants.values())
        ) != {1: 4, 2: 2, 3: 1}:
            raise ValueError("Incomplete or unexpected seven-clip profile: " + source)
        reverb = [len(labels) for labels in variants.values() if "Reverb" in labels]
        profiles[source] = Profile(reverb.count(1), len(reverb) - reverb.count(1))
    return profiles


def reverb_totals(counts):
    return Profile(
        sum(p.single_reverb * n for p, n in counts.items()),
        sum(p.multi_reverb * n for p, n in counts.items()),
    )


def validation_quotas(pool, test):
    """Round each proportional source quota up or down, jointly over all strata."""
    n_pool, n_test = sum(pool.values()), sum(test.values())
    floor, remainder = {}, {}
    for profile, n in pool.items():
        floor[profile], remainder[profile] = divmod(VAL_N * n, n_pool)
    baseline = reverb_totals(floor)
    available, reference = reverb_totals(pool), reverb_totals(test)

    def largest_gap(selected, total, benchmark, clips_per_source):
        target = Fraction(benchmark, n_test * clips_per_source)
        train = Fraction(total - selected, TRAIN_N * clips_per_source)
        val = Fraction(selected, VAL_N * clips_per_source)
        return max(abs(train - target), abs(val - target))

    @cache
    def gaps(single, multi):
        overall = largest_gap(single + multi, sum(available), sum(reference), 7)
        within = max(
            largest_gap(single, available.single_reverb, reference.single_reverb, 4),
            largest_gap(multi, available.multi_reverb, reference.multi_reverb, 3),
        )
        return overall, within

    def cost(extra):
        single = baseline.single_reverb + sum(p.single_reverb for p in extra)
        multi = baseline.multi_reverb + sum(p.multi_reverb for p in extra)
        return (*gaps(single, multi), -sum(remainder[p] for p in extra))

    candidates = sorted(p for p in pool if remainder[p])
    # At most 20 profiles (0–4 single reverb × 0–3 multiple reverb).
    extra = min(combinations(candidates, VAL_N - sum(floor.values())), key=cost)
    return Counter(floor) + Counter(extra)


def id_digest(ids):
    return hashlib.sha256(
        "".join(s + "\n" for s in sorted(ids)).encode("utf-8")
    ).hexdigest()


def counts_for(profiles):
    n = len(profiles)
    single, multi = reverb_totals(Counter(profiles.values()))
    return dict(
        sources=n,
        clips=7 * n,
        single=4 * n,
        double=2 * n,
        triple=n,
        double_or_triple=3 * n,
        reverb=single + multi,
        single_reverb=single,
        double_or_triple_reverb=multi,
        reverb_pct=round(100 * (single + multi) / (7 * n), 6),
    )


def build(metadata):
    audit = json.loads((VAL_DIR / "clean_splits_audit.json").read_text())
    sources, clips = read_catalog(metadata, audit)
    manifests = verify_manifests(clips["val"], audit)
    pool, test = source_profiles(clips["val"]), source_profiles(clips["test"])
    buckets = defaultdict(list)
    for source, profile in pool.items():
        buckets[profile].append(source)
    pool_counts, test_counts = Counter(pool.values()), Counter(test.values())
    quotas = validation_quotas(pool_counts, test_counts)

    def rank(source):
        return hashlib.sha256(f"{SEED}:{source}".encode("utf-8")).digest(), source

    val = {
        s for p, group in buckets.items() for s in sorted(group, key=rank)[: quotas[p]]
    }
    train = set(pool) - val
    union = train | val
    if (len(train), len(val)) != (TRAIN_N, VAL_N) or union != sources["val"]:
        raise ValueError("Clean split sizes or coverage differ")
    overlaps = {
        "train_intersect_val": sorted(train & val),
        "clean_union_intersect_official_test": sorted(union & sources["test"]),
        "clean_union_intersect_sonicmaster_train": sorted(union & sources["train"]),
    }
    if any(overlaps.values()):
        raise ValueError(f"Source leakage: {overlaps}")
    return {
        "phase": "Hybrid-V5 C2",
        "seed": SEED,
        "train_sources": sorted(train),
        "val_sources": sorted(val),
        "inputs": {
            "metadata_url": URL,
            "dataset_revision": REV,
            "metadata_sha256": audit["metadata_sha256"],
            "c1_manifests_sha256": manifests,
        },
        "stratification": {
            "profile": "Counts of Reverb clips among the four single and the three double/triple clips per source.",
            "allocation": "Each validation stratum gets floor or ceil of 80/500 of its official-val sources. Minimize the worst train/val absolute gap to official-test reverb prevalence, first overall, then within single and multiple. Ties prefer larger total remainders, then lexicographically first rounded-up profiles.",
            "selection": "First k per stratum ordered by SHA-256 of UTF-8 seed:source_id, breaking ties by source_id.",
            "strata": [
                dict(
                    single_reverb=p.single_reverb,
                    multi_reverb=p.multi_reverb,
                    official_val=pool_counts[p],
                    official_test=test_counts[p],
                    train=pool_counts[p] - quotas[p],
                    val=quotas[p],
                )
                for p in sorted(pool_counts.keys() | test_counts.keys())
            ],
        },
        "balance": {
            "Train_V5_Clean": counts_for({s: pool[s] for s in train}),
            "Val_V5_Clean": counts_for({s: pool[s] for s in val}),
            "official_val": counts_for(pool),
            "official_test": counts_for(test),
        },
        "audit": {
            "official_source_counts": {k: len(v) for k, v in sources.items()},
            "intersections": overlaps,
            "roster_hash_format": "SHA-256 of sorted UTF-8 IDs with LF after every ID.",
            "official_source_sha256": {k: id_digest(v) for k, v in sources.items()},
            "clean_clip_sha256": {
                k: id_digest(
                    sid for sid, (src, _) in clips["val"].items() if src in subset
                )
                for k, subset in (("train", train), ("val", val))
            },
        },
    }


def write_lock(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    content = (
        json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    ).encode("utf-8")
    # Publish the complete file once, including when two callers build it together.
    with TemporaryDirectory(dir=path.parent) as tmp:
        staged = Path(tmp) / path.name
        staged.write_bytes(content)
        try:
            os.link(staged, path)
        except FileExistsError:
            if json.loads(path.read_bytes()) != data:
                raise ValueError(f"Existing C2 lock differs: {path}") from None


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--metadata",
        type=Path,
        required=True,
        help="Pinned SonicMasterdataset.jsonl from C1",
    )
    parser.add_argument("--out", type=Path, default=OUTPUT)
    args = parser.parse_args()
    result = build(args.metadata)
    write_lock(args.out, result)
    for name, group in result["balance"].items():
        print(
            name,
            group["sources"],
            "sources,",
            group["clips"],
            "clips,",
            group["reverb"],
            "reverb",
        )
