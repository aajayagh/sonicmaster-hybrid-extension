"""Validation and stable ordering of the three authorized non-official cohorts."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

SIZES = {"independent": (60, 7), "c5": (50, 1), "medley": (2, 8)}
FILENAMES = {"independent": "corruptions.json", "c5": "c5.json"}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def ordered(which, rows, key=lambda row: row):
    """Keep every record and all its bound paths together when changing order."""
    n_sources, n_variants = SIZES[which]
    rows = list(rows)
    require(len(rows) == n_sources * n_variants, "Clip count changed")
    result = sorted(rows, key=lambda item: key(item)["sample_id"])
    ids = [key(x)["sample_id"] for x in result]
    sources = Counter(key(x)["source_id"] for x in result)
    require(len(ids) == len(set(ids)), "Duplicate clip ID")
    require(len(sources) == n_sources and set(sources.values()) == {n_variants}, "Unbalanced sources")
    for item in result:
        row = key(item)
        sid, src = row["sample_id"], row["source_id"]
        require(Path(sid).name == sid and Path(src).name == src, "Invalid ID")
        if which == "independent":
            require(sid in {f"{src}_deg{i}" for i in range(1, 8)}, "Unexpected variant")
        elif which == "medley":
            require(sid == src + "_" + row["case"], "Unexpected Medley case")
        else:
            require(sid == src, "Unexpected C5 ID")
    return result


def fingerprint(rows):
    payload = [[row["sample_id"],row["source_id"]] for row in rows]
    return sha256(json.dumps(payload, separators=(",", ":")).encode()).hexdigest()


def registered(which, external, medley):
    if which == "medley":
        records = json.loads(medley.read_bytes())
    else:
        records = json.loads((external / FILENAMES[which]).read_bytes())["rows"]
        cohort = json.loads((external / "maestro_manifest.json").read_bytes())["rows"]
        role = "confirm" if which == "independent" else "C5"
        expected = {r["source_id"] for r in cohort if r["role"] == role}
        require({r["source_id"] for r in records} == expected, "Unexpected source membership")
    return ordered(which, records)


def verify_teacher(receipt, external, parity, teacher_code, inference_code):
    """Verify all 470 teacher records against the originals before staging a candidate."""
    require(receipt["code_sha256"] == sha256(teacher_code.read_bytes()).hexdigest(), "Teacher job code changed")
    require(receipt["runner_sha256"] == sha256(inference_code.read_bytes()).hexdigest(), "V36 runner changed")
    original = json.loads(parity.read_bytes())
    require(original["passed"] and len(original["rows"]) == 10 and all(r["byte_equal"] for r in original["rows"]),
            "A0 byte parity absent")
    for field in ("teacher_commit", "revisions", "weight_sha256", "steps", "solver", "seed",
                  "precision", "guidance", "duration_s"):
        require(receipt["config"][field] == original["config"][field], f"Unexpected teacher {field}")
    require(receipt["config"]["backend"] == "cuda", "Unexpected teacher backend")
    expected = {}
    for which, name in FILENAMES.items():
        require(receipt["inputs"][name] == sha256((external/name).read_bytes()).hexdigest(), f"Changed {name}")
        kind = "inputs" if which=="independent" else "c5"
        for row in registered(which, external, None):
            sid = row["sample_id"]
            require(sid not in expected, "C5 and confirmation overlap")
            expected[sid] = (kind, row["input_sha256"])
    rows = receipt["rows"]
    require(len(rows) == len(expected) == 470, "Incorrect teacher roster size")
    observed = {r["sample_id"]:(r["kind"],r["input_sha256"]) for r in rows}
    require(observed == expected, "Teacher IDs or input digests differ")
    require(all(r["frames"] == 1320960 and re.fullmatch("[a-f0-9]{64}",r["sha256"]) for r in rows),
            "Malformed teacher output receipt")


def preflight():
    from .remote import check
    from .build_val import R
    check()
    report = {}
    for which in SIZES:
        rows = registered(which, R/"external", Path("artifacts/v36/medley/sample_manifest.json"))
        ids = [row["sample_id"] for row in rows]
        require(sorted(ids) == ids, "Ordering does not match the scorer")
        require(ordered(which, reversed(rows)) == rows, "Order-dependent roster check")
        require(ordered(which, [(r, r["sample_id"]) for r in reversed(rows)], lambda x:x[0])
                == [(r,r["sample_id"]) for r in rows], "Row and sidecar detached")
        for invalid in (rows[:-1], rows[:-1]+rows[:1], [{**rows[0],"source_id":"invalid"}]+rows[1:]):
            try:
                ordered(which, invalid)
            except ValueError:
                continue
            raise AssertionError("Invalid manifest accepted")
        report[which] = dict(rows=len(ids), sources=len({r["source_id"] for r in rows}),
                             ordered_id_sha256=fingerprint(rows))
    print(json.dumps(dict(scope="Manifest and binding checks only. No audio, inference or scores.",
                          checks=["sorted","reverse","sidecar_binding","missing","duplicate","source_mismatch"],
                          cohorts=report),indent=2))


if __name__ == "__main__":
    preflight()
