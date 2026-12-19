"""Read-only A1/ResearchBank contract for the SonicMaster A2 parallel study.

Bank partitions describe the source experiment.  A1 partitions describe the
downstream study.  They may differ inside the original training tracks; neither
is silently rewritten.  Audio/case identity and train/validation/test membership
remain mandatory.  This module performs no model loading or network writes.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path, PurePosixPath
import hashlib
import io
import json
import os
import re
import tempfile
import zipfile

import numpy as np
import pandas as pd

CONTRACT_SCHEMA = "D025_A2_PARALLEL_DATA_CONTRACT_V1"
A1_CANDIDATE_SHA = "c3a258259671afbe37201e1c525956fffe9faf5d7acb94c677389b52155b0f5e"
A1_POOL = ["COPY", "DSP_ADAPTIVE", "E0_GENERIC", "GLOBAL50_GENERIC", "HERMITE",
           "MASKED_TCN", "WPE_LONG25", "TAIL_NET", "CLIP_LOCKED", "ROOM_LOCKED",
           "PARALLEL", "SEQUENTIAL", "FREQ_SELECTIVE", "RESIDUAL25"]
A1_CORE_FILES = ("candidate_metrics.csv", "input_features.csv", "split.json",
                 "run_identity.json", "A1_OBJECTIVE_COMPLETE.json", "A1_COMPLETE.json")
PHYSICAL_FIELDS = ("track", "kind", "severity", "seed", "window", "audited", "cohort", "split")
CONTEXT_FIELDS = ("context_start", "context_seconds", "eval_start", "eval_seconds")
PARTITIONS = ("fit", "calibration", "validation")


class DataContractError(RuntimeError):
    """Actionable contract error; callers should save it in their status report."""


def canonical_bytes(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("utf-8")


def object_sha(value):
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def file_sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def _json(data, name):
    try:
        return json.loads(data)
    except Exception as exc:
        raise DataContractError(f"Invalid JSON in {name}: {exc}") from exc


def _write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(canonical_bytes(value))
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def _safe_relative(rel):
    if not isinstance(rel, str) or "\\" in rel:
        raise DataContractError(f"Invalid relative artifact path: {rel!r}")
    pure = PurePosixPath(rel)
    if pure.is_absolute() or not pure.parts or any(x in ("..", ".") for x in pure.parts):
        raise DataContractError(f"Unsafe relative artifact path: {rel!r}")
    return pure


def _valid_hash(value, label):
    if not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{64}", value) is None:
        raise DataContractError(f"Missing/invalid SHA256: {label}")
    return value


@dataclass
class BankContext:
    root: Path
    complete: dict
    protocol: dict
    ph: str
    inventory: dict

    def __getitem__(self, key):
        return getattr(self, key)

    def get(self, key, default=None):
        return getattr(self, key, default)

    def bank_file(self, rel):
        """Authenticate a Bank artifact against the authenticated inventory."""
        pure = _safe_relative(rel)
        path = self.root.joinpath(*pure.parts)
        entry = self.inventory.get(rel)
        if not isinstance(entry, dict):
            raise DataContractError(f"Bank inventory does not contain {rel}")
        expected = _valid_hash(entry.get("sha256"), "inventory:" + rel)
        if not path.is_file():
            raise DataContractError(f"Bank artifact missing: {path}")
        if path.stat().st_size != entry.get("bytes"):
            raise DataContractError(f"Bank artifact size mismatch: {rel}")
        if file_sha(path) != expected:
            raise DataContractError(f"Bank artifact SHA256 mismatch: {rel}")
        return path


def _load_bank_directory(directory):
    directory = Path(directory)
    mark = directory / "RESEARCHBANK_COMPLETE.json"
    complete = _json(mark.read_bytes(), str(mark))
    if (complete.get("mode"), complete.get("cases"), complete.get("test")) != ("FULL", 690, 0):
        raise DataContractError(f"Expected FULL ResearchBank with 690 cases and test=0: {directory}")
    inventory_path = directory / "inventory.json"
    expected_inv = _valid_hash(complete.get("inventory_sha256"), "Bank inventory")
    if not inventory_path.is_file() or file_sha(inventory_path) != expected_inv:
        raise DataContractError(f"ResearchBank inventory hash mismatch: {directory}")
    inventory = _json(inventory_path.read_bytes(), str(inventory_path))
    if not isinstance(inventory, dict):
        raise DataContractError("Bank inventory must be a mapping")
    ph = _valid_hash(complete.get("protocol_hash"), "Bank protocol")
    bank = BankContext(directory, complete, {}, ph, inventory)
    protocol_path = bank.bank_file("cache/protocol.json")
    protocol = _json(protocol_path.read_bytes(), str(protocol_path))
    if object_sha(protocol) != ph:
        raise DataContractError(f"Bank protocol hash mismatch: {directory}")
    bank.protocol = protocol
    for rel in ("cache/index.json", "cache/case_plan.json"):
        bank.bank_file(rel)
    return bank


def load_bank(root, override=""):
    """Select exactly one content identity of an extracted FULL ResearchBank.

    Identical copies are accepted. Different complete Banks require an explicit
    override, even if their directory names look similar. No huge ZIP is unpacked.
    """
    selected = Path(override) if override else Path(root)
    if not selected.exists():
        raise DataContractError(f"Bank search path does not exist: {selected}")
    if selected.is_file():
        if selected.name != "RESEARCHBANK_COMPLETE.json":
            raise DataContractError("Attach the extracted ResearchBank folder; Bank ZIP unpacking is disabled")
        directories = [selected.parent]
    elif (selected / "RESEARCHBANK_COMPLETE.json").is_file():
        directories = [selected]
    else:
        directories = sorted({p.parent for p in selected.rglob("RESEARCHBANK_COMPLETE.json")})
    if not directories:
        raise DataContractError(f"No RESEARCHBANK_COMPLETE.json under {selected}; attach ResearchBank v1 Final")
    accepted = []
    rejected = []
    for directory in directories:
        try:
            accepted.append(_load_bank_directory(directory))
        except Exception as exc:
            rejected.append({"path": str(directory), "reason": str(exc)})
    if not accepted:
        raise DataContractError("No valid FULL ResearchBank. " + json.dumps(rejected, ensure_ascii=False))
    signatures = {(b.ph, b.complete["inventory_sha256"]) for b in accepted}
    if len(signatures) != 1:
        raise DataContractError("Ambiguous ResearchBank sources; set BANK_OVERRIDE to one verified root: " +
                                ", ".join(str(b.root) for b in accepted))
    return sorted(accepted, key=lambda b: (len(str(b.root)), str(b.root)))[0]


def _a1_entries(root, override=""):
    selected = Path(override) if override else Path(root)
    if not selected.exists():
        raise DataContractError(f"A1 search path does not exist: {selected}")
    if selected.is_file():
        if selected.name == "A1_COMPLETE.json":
            return [("dir", selected.parent)]
        if zipfile.is_zipfile(selected):
            return [("zip", selected)]
        raise DataContractError(f"A1_OVERRIDE is neither a ZIP nor an A1 marker: {selected}")
    entries = [("dir", p.parent) for p in selected.rglob("A1_COMPLETE.json")]
    for path in selected.rglob("*"):
        if not path.is_file() or path.suffix.lower() != ".zip":
            continue
        try:
            with zipfile.ZipFile(path) as archive:
                is_a1 = any(PurePosixPath(n).name == "A1_COMPLETE.json" for n in archive.namelist())
            if is_a1 or "candidatebank" in path.stem.lower():
                entries.append(("zip", path))
        except (OSError, zipfile.BadZipFile):
            if "candidatebank" in path.stem.lower():
                entries.append(("zip", path))
    return sorted(set(entries), key=lambda item: (item[0], str(item[1])))


def _read_a1(kind, path):
    if kind == "dir":
        missing = [name for name in A1_CORE_FILES if not (path / name).is_file()]
        if missing:
            raise DataContractError("Missing A1 files: " + ", ".join(missing))
        raw = {name: (path / name).read_bytes() for name in A1_CORE_FILES}
        if (path / "case_plan.json").is_file():
            raw["case_plan.json"] = (path / "case_plan.json").read_bytes()
        return raw
    with zipfile.ZipFile(path) as archive:
        infos = [info for info in archive.infolist() if not info.is_dir()]
        names = [info.filename for info in infos]
        if len(names) != len(set(names)):
            raise DataContractError("Duplicate ZIP member names in A1 source")
        for name in names:
            _safe_relative(name)
        prefixes = set()
        for name in names:
            if PurePosixPath(name).name == "A1_COMPLETE.json":
                prefix = name[:-len("A1_COMPLETE.json")]
                if all(prefix + wanted in names for wanted in A1_CORE_FILES):
                    prefixes.add(prefix)
        if len(prefixes) != 1:
            raise DataContractError(f"Expected one complete A1 member set, found {sorted(prefixes)}")
        prefix = next(iter(prefixes))
        # ZipFile.read authenticates each selected member's CRC, without scanning
        # unrelated model/audio members that may be very large.
        raw = {name: archive.read(prefix + name) for name in A1_CORE_FILES}
        if prefix + "case_plan.json" in names:
            raw["case_plan.json"] = archive.read(prefix + "case_plan.json")
        return raw


def _split_contract(split):
    expected = {"fit": 30, "calibration": 10, "validation": 12, "test_reserved": 12}
    if not isinstance(split, dict):
        raise DataContractError("A1 split.json must be an object")
    lookup = {}
    for part, length in expected.items():
        tracks = split.get(part)
        if not isinstance(tracks, list) or len(tracks) != length or len(set(tracks)) != length:
            raise DataContractError(f"A1 split {part} must contain {length} unique tracks")
        for track in tracks:
            if not isinstance(track, str) or not track:
                raise DataContractError(f"Invalid track in A1 split {part}")
            if track in lookup:
                raise DataContractError(f"A1 track leakage: {track} in {lookup[track]} and {part}")
            lookup[track] = part
    return lookup


def _rows_by_id(rows, label, expected_length):
    if not isinstance(rows, list) or len(rows) != expected_length:
        raise DataContractError(f"{label} must contain {expected_length} rows")
    result = {}
    for row in rows:
        if not isinstance(row, dict):
            raise DataContractError(f"{label} row is not an object")
        cid = str(row.get("cache_id", ""))
        if re.fullmatch(r"[0-9a-f]{32}", cid) is None or cid in result:
            raise DataContractError(f"{label} missing, malformed or duplicate cache_id: {cid}")
        result[cid] = row
    return result


def _same_field(left, right, key, cid, label):
    # JSON numeric types may differ, but booleans and nulls must not be coerced
    # through strings and thereby accepted as new physical identities.
    if (key not in left or key not in right or left[key] != right[key] or
            isinstance(left.get(key), bool) != isinstance(right.get(key), bool)):
        raise DataContractError(f"{label} mismatch {cid} {key}: {left.get(key)!r} != {right.get(key)!r}")


def _validate_a1(raw_input, bank, bank_plan, bank_index):
    raw = dict(raw_input)
    identity = _json(raw["run_identity.json"], "run_identity.json")
    objective = _json(raw["A1_OBJECTIVE_COMPLETE.json"], "A1_OBJECTIVE_COMPLETE.json")
    complete = _json(raw["A1_COMPLETE.json"], "A1_COMPLETE.json")
    if not all(x.get("mode") == "FULL" for x in (identity, objective, complete)):
        raise DataContractError("A1 FULL completion markers missing")
    if objective.get("identity") != identity or complete.get("identity") != identity:
        raise DataContractError("A1 complete/objective/run identity mismatch")
    if identity.get("bank") != bank.ph:
        raise DataContractError("A1 source Bank protocol differs from selected ResearchBank")
    if identity.get("candidate_code") != A1_CANDIDATE_SHA or identity.get("pool") != A1_POOL:
        raise DataContractError("A1 candidate implementation/pool is not the pinned D025A1 contract")
    split = _json(raw["split.json"], "split.json")
    track_part = _split_contract(split)
    features = pd.read_csv(io.BytesIO(raw["input_features.csv"]), dtype={
        "cache_id": str, "track": str, "kind": str, "partition": str})
    metadata = ["cache_id", "track", "kind", "partition"]
    if not set(metadata).issubset(features.columns):
        raise DataContractError("A1 input_features.csv lacks metadata columns")
    if len(features) != 438 or features.cache_id.nunique() != 438 or features[metadata].isna().any().any():
        raise DataContractError("A1 features must contain 438 unique, complete cases")
    feature_names = [c for c in features if c not in metadata]
    if len(feature_names) != 99:
        raise DataContractError(f"A1 feature schema expected 99 values, found {len(feature_names)}")
    try:
        feature_values = features[feature_names].to_numpy(np.float64)
    except (TypeError, ValueError) as exc:
        raise DataContractError("A1 feature values are not numeric") from exc
    if not np.isfinite(feature_values).all():
        raise DataContractError("A1 input features contain NaN or infinity")
    counts = features.partition.value_counts().to_dict()
    if counts != {"fit": 180, "calibration": 60, "validation": 198}:
        raise DataContractError(f"Unexpected A1 case partition counts: {counts}")
    ids = features.cache_id.tolist()
    identity_ids = identity.get("cases")
    if not isinstance(identity_ids, list) or len(identity_ids) != 438 or len(set(identity_ids)) != 438 or set(identity_ids) != set(ids):
        raise DataContractError("A1 identity case IDs disagree with input features")
    if not set(ids).issubset(bank_plan) or not set(ids).issubset(bank_index):
        raise DataContractError("A1 cache IDs absent from the authenticated Bank plan/index")

    # Verify original train/validation/test membership over the entire Bank.
    for cid, planned in bank_plan.items():
        source_split = planned.get("split")
        part = track_part.get(planned.get("track"))
        permitted = "train" if part in ("fit", "calibration") else "val" if part == "validation" else None
        if permitted is None or source_split != permitted:
            raise DataContractError(f"Bank/A1 original train/validation/test boundary mismatch: {cid}")
        index_row = bank_index[cid]
        for field in PHYSICAL_FIELDS:
            _same_field(planned, index_row, field, cid, "Bank plan/index")
        allowed_parts = {"fit", "calibration"} if permitted == "train" else {"validation"}
        if planned.get("partition") not in allowed_parts or index_row.get("partition") not in allowed_parts:
            raise DataContractError(f"Bank partition crosses original split: {cid}")

    supplied = None
    if "case_plan.json" in raw:
        supplied = _rows_by_id(_json(raw["case_plan.json"], "A1 case_plan.json"), "A1 case_plan", 438)
        if set(supplied) != set(ids):
            raise DataContractError("A1 case plan IDs disagree with features")
    rows, differences = [], []
    feature_lookup = features.set_index("cache_id", drop=False)
    for cid in ids:
        planned = bank_plan[cid]
        cached = bank_index[cid]
        feat = feature_lookup.loc[cid]
        human_case = planned.get("case")
        if not isinstance(human_case, str) or human_case == cid or not human_case.startswith(str(planned["track"]) + "_"):
            raise DataContractError(f"Bank canonical source case invalid: {cid}")
        if cached.get("case") not in (cid, human_case):
            raise DataContractError(f"Bank cache index case alias unrecognized: {cid}")
        expected_part = track_part.get(str(feat.track))
        if (expected_part not in PARTITIONS or str(feat.partition) != expected_part or
                str(feat.track) != str(planned["track"]) or str(feat.kind) != str(planned["kind"])):
            raise DataContractError(f"A1 feature/split/Bank physical metadata mismatch: {cid}")
        for key in CONTEXT_FIELDS:
            if key in planned or key in cached:
                _same_field(planned, cached, key, cid, "Bank context")
        for key in ("input_sha256", "reference_sha256"):
            _valid_hash(cached.get(key), cid + ":" + key)
            if key in planned and planned[key] != cached[key]:
                raise DataContractError(f"Bank plan/index waveform hash conflict: {cid} {key}")
        if "protocol" in cached and cached["protocol"] != bank.ph:
            raise DataContractError(f"Bank index protocol conflict: {cid}")
        source = supplied.get(cid) if supplied else None
        if source is not None:
            for key in PHYSICAL_FIELDS:
                _same_field(planned, source, key, cid, "A1 plan/Bank physical identity")
            for key in CONTEXT_FIELDS:
                if key in planned or key in source:
                    _same_field(planned, source, key, cid, "A1 context")
            if source.get("partition") != expected_part:
                raise DataContractError(f"A1 supplied case plan/study partition conflict: {cid}")
            if source.get("case") not in (human_case, cid):
                raise DataContractError(f"A1 supplied case alias unrecognized: {cid}")
            if source.get("source_case", human_case) != human_case:
                raise DataContractError(f"A1 source_case conflicts with Bank canonical case: {cid}")
            for key in ("input_sha256", "reference_sha256"):
                if key in source and source[key] != cached[key]:
                    raise DataContractError(f"A1 plan/Bank waveform hash conflict: {cid} {key}")
            if "protocol" in source and source["protocol"] != bank.ph:
                raise DataContractError(f"A1 supplied protocol conflict: {cid}")
        row = dict(cached)
        row.update(planned)
        row.update(case=human_case, source_case=human_case, cache_id=cid, protocol=bank.ph,
                   input_sha256=cached["input_sha256"], reference_sha256=cached["reference_sha256"],
                   partition=expected_part, bank_partition=planned["partition"],
                   bank_index_partition=cached["partition"])
        rows.append(row)
        if planned["partition"] != expected_part or cached["partition"] != expected_part:
            differences.append({"cache_id": cid, "case": human_case, "track": planned["track"],
                                "study_partition": expected_part, "bank_partition": planned["partition"],
                                "bank_index_partition": cached["partition"]})

    metrics = pd.read_csv(io.BytesIO(raw["candidate_metrics.csv"]), dtype={
        "cache_id": str, "case": str, "track": str, "kind": str, "partition": str, "method": str})
    required = ["cache_id", "case", "track", "kind", "partition", "method", "MSE", "NMSE"]
    if not set(required).issubset(metrics.columns) or metrics[required].isna().any().any():
        raise DataContractError("A1 candidate metrics lack required metadata/core metric values")
    if metrics.duplicated(["cache_id", "method"]).any():
        raise DataContractError("A1 has duplicate (cache_id, method) metric rows")
    if set(metrics.cache_id) != set(ids) or objective.get("rows") != len(metrics):
        raise DataContractError("A1 objective marker/case coverage differs from candidate_metrics.csv")
    core = metrics[["MSE", "NMSE"]].to_numpy(np.float64)
    if not np.isfinite(core).all() or (core < 0).any():
        raise DataContractError("A1 core metrics must be finite and nonnegative")
    physical = {row["cache_id"]: row for row in rows}
    for item in metrics[["cache_id", "case", "track", "kind", "partition"]].drop_duplicates().itertuples(index=False):
        expected = physical[item.cache_id]
        if any(getattr(item, k) != expected[k] for k in ("case", "track", "kind", "partition")):
            raise DataContractError(f"A1 metric row metadata conflicts with study plan: {item.cache_id}")
    forbidden = {"HYBRID_LOCKED_KNOWN", "DSP_PRACTICAL_KNOWN", "NEURAL_KNOWN", "ORACLE_CORE_KNOWN"}
    if not metrics[(metrics.partition != "validation") & metrics.method.isin(forbidden)].empty:
        raise DataContractError("Validation-only known-label comparators appear in A1 fit/calibration")
    trainable_methods = ["COPY"] + ["SAFE_" + name for name in A1_POOL if name != "COPY"]
    selected = metrics[metrics.method.isin(trainable_methods)]
    if len(selected) != 438 * len(trainable_methods):
        raise DataContractError("A1 COPY + SAFE training pool does not cover every case exactly once")
    if not selected.groupby("cache_id").method.nunique().eq(len(trainable_methods)).all():
        raise DataContractError("A1 COPY + SAFE pool missing case/method pairs")
    audit = {"schema": CONTRACT_SCHEMA, "status": "PASS", "cases": 438,
             "study_partition_authority": "A1 split.json + features + metrics + optional case_plan",
             "physical_identity_authority": "SHA256-verified Bank case_plan + index",
             "original_train_validation_test_boundaries_verified": True,
             "partition_differences": len(differences),
             "tracks_with_partition_differences": len({x["track"] for x in differences}),
             "records": differences,
             "plan_provenance": "A1_PLAN_VERIFIED" if supplied is not None else "BANK_PHYSICAL_PLAN_WITH_A1_STUDY_SPLIT"}
    # A common canonical case plan makes ZIP, extracted and missing-optional-plan
    # representations produce the same downstream identity.
    raw["case_plan.json"] = canonical_bytes(rows)
    for name in A1_CORE_FILES:
        if name.endswith(".json"):
            raw[name] = canonical_bytes(_json(raw[name], name))
    files_sha = {name: hashlib.sha256(value).hexdigest() for name, value in sorted(raw.items())}
    return {"raw": raw, "identity": identity, "files_sha": files_sha,
            "features": features, "metrics": metrics, "split": split, "rows": rows,
            "partition_audit": audit, "feature_names": feature_names,
            "trainable_methods": trainable_methods}


def discover_a1(root, bank, override="", report_dir=None):
    """Discover, authenticate and reconcile one complete A1 content identity."""
    plan = _rows_by_id(_json(bank.bank_file("cache/case_plan.json").read_bytes(), "Bank case_plan"),
                      "Bank case_plan", 690)
    index = _rows_by_id(_json(bank.bank_file("cache/index.json").read_bytes(), "Bank index"),
                       "Bank index", 690)
    if set(plan) != set(index):
        raise DataContractError("Bank plan/index cache ID sets disagree")
    entries = _a1_entries(root, override)
    accepted, rejections = [], []
    for kind, path in entries:
        try:
            result = _validate_a1(_read_a1(kind, path), bank, plan, index)
            result["source"] = {"kind": kind, "path": str(path)}
            accepted.append(result)
            print("[A1 SOURCE VERIFIED]", kind, str(path), flush=True)
        except Exception as exc:
            rejection = {"kind": kind, "path": str(path), "error_type": type(exc).__name__, "reason": str(exc)}
            rejections.append(rejection)
            print("[A1 SOURCE REJECTED]", str(path), type(exc).__name__, str(exc), flush=True)
    diagnostic = {"schema": CONTRACT_SCHEMA, "inspected": len(entries), "accepted": len(accepted),
                  "accepted_sources": [x["source"] for x in accepted], "rejected": rejections}
    if report_dir is not None:
        _write_json(Path(report_dir) / "source_rejections.json", diagnostic)
    if not accepted:
        details = "; ".join(Path(x["path"]).name + ": " + x["reason"] for x in rejections)
        raise DataContractError("No verified COMPLETE A1 source. " +
                                (details if details else "No A1_COMPLETE.json or A1 CandidateBank ZIP found.") +
                                " Check source_rejections.json; set A1_OVERRIDE to the intended extracted folder or ZIP.")
    signatures = {object_sha({"identity": x["identity"], "files_sha": x["files_sha"]}) for x in accepted}
    if len(signatures) != 1:
        raise DataContractError("Ambiguous incompatible COMPLETE A1 sources; set A1_OVERRIDE explicitly: " +
                                ", ".join(x["source"]["path"] for x in accepted))
    accepted.sort(key=lambda x: (x["source"]["kind"] != "dir", x["source"]["path"]))
    result = accepted[0]
    result["discovery_audit"] = diagnostic
    if report_dir is not None:
        _write_json(Path(report_dir) / "partition_audit.json", result["partition_audit"])
    print("[A1 CONTRACT PASS] 438 cases; partition differences preserved:",
          result["partition_audit"]["partition_differences"], flush=True)
    return result
