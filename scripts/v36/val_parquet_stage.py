"""Read official val inputs through an allowlisted Arrow scan of pinned Parquet data."""

import csv
import hashlib
import io
import json
import struct
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.dataset as ds
import pyarrow.parquet as pq
import requests
import soundfile as sf

from scripts.v36.val_catalog import BASE, sidecar
from scripts.v36.val_manifest import REV


class RangeUnavailable(OSError):
    """A transient transfer failure persisted for a bounded number of attempts."""


class InputColumns(io.RawIOBase):
    """Expose ID, one audio signal and its rate, plus the Parquet footer."""

    def __init__(self, url, *, signal="input"):
        if signal not in {"input", "gt"}:
            raise ValueError("Unknown SonicMaster audio column")
        self.columns = ["id", signal + "_sr", signal + "_flac"]
        self.url = url
        self.pos = 0
        tail, header = self.request("-8")
        self.length = int(header.split("/")[-1])
        n = struct.unpack("<I", tail[:4])[0]
        if tail[4:] != b"PAR1" or not 0 < n < 8 << 20:
            raise ValueError("Unexpected Parquet footer")
        start = self.length - 8 - n
        body, _ = self.request(f"{start}-{self.length - 9}")
        self.footer = body + tail
        meta = pq.read_metadata(io.BytesIO(b"PAR1" + self.footer))
        self.static = [(0, b"PAR1"), (start, self.footer)]
        self.parts = []
        for i in range(meta.num_row_groups):
            group = meta.row_group(i)
            for c in range(group.num_columns):
                col = group.column(c)
                if col.path_in_schema.split(".")[0] in self.columns:
                    offset = (
                        col.dictionary_page_offset
                        if col.has_dictionary_page
                        else col.data_page_offset
                    )
                    self.parts.append((offset, offset + col.total_compressed_size))
        self.transferred = 0

    def request(self, extent):
        # Keep received bytes on a short read. The next request starts at the
        # first missing byte and uses a smaller interval, never the full page.
        data = bytearray()
        start = end = None
        if not extent.startswith("-"):
            start, end = map(int, extent.split("-"))
        attempts = 0
        width = 2 << 20
        length = None
        while end is None or len(data) < end - start + 1:
            current = start + len(data) if start is not None else None
            requested = (
                extent
                if current is None
                else f"{current}-{min(end, current + width - 1)}"
            )
            params = {"v36_interval": requested}
            if attempts:
                params["v36_retry"] = str(attempts)
            try:
                with requests.get(
                    self.url,
                    params=params,
                    headers={"Range": "bytes=" + requested},
                    timeout=(20, 90),
                    stream=True,
                ) as r:
                    r.raise_for_status()
                    if r.status_code != 206:
                        raise ValueError("Source did not honor a byte range")
                    bounds, total = r.headers["Content-Range"].split()[1].split("/")
                    lo, hi = map(int, bounds.split("-"))
                    if current is not None and bounds != requested:
                        raise ValueError("Unexpected range in response")
                    if current is None:
                        if hi - lo + 1 != int(extent[1:]):
                            raise ValueError("Unexpected suffix range")
                        start, end = lo, hi
                    if length is not None and total != length:
                        raise ValueError("Object size changed")
                    length = total
                    for block in r.iter_content(16 << 10):
                        data.extend(block)
                    if len(data) != hi - start + 1:
                        raise ValueError("Invalid byte count")
                attempts = 0
            except (
                requests.ConnectionError,
                requests.Timeout,
                requests.exceptions.ChunkedEncodingError,
                requests.HTTPError,
            ) as exc:
                reason = type(exc).__name__
                if isinstance(exc, requests.HTTPError):
                    status = exc.response.status_code
                    if status not in (408, 429, 500, 502, 503, 504):
                        raise ValueError(f"Permanent HTTP {status} for input range") from None
                    reason = f"HTTP {status}"
                attempts += 1
                if attempts >= 3:
                    raise RangeUnavailable(f"{reason} reading bytes {requested}") from None
                width = max(256 << 10, width // 2)
        return bytes(data), f"bytes {start}-{end}/{length}"

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, offset, whence=0):
        p = (0 if whence == 0 else self.pos if whence == 1 else self.length) + offset
        if p < 0:
            raise OSError("Negative seek")
        self.pos = p
        return p

    def read(self, size=-1):
        start = self.pos
        end = self.length if size < 0 else min(self.length, start + size)
        if end <= start:
            return b""
        self.pos = end
        result = bytearray(end - start)
        for s, b in self.static:
            lo, hi = max(start, s), min(end, s + len(b))
            if hi > lo:
                result[lo - start : hi - start] = b[lo - s : hi - s]
        ranges = []
        step = 2 << 20
        for left, right in self.parts:
            lo, hi = max(left, start), min(right, end)
            ranges.extend((s, min(s + step, hi)) for s in range(lo, hi, step))

        def fill(interval):
            lo, hi = interval
            data, _ = self.request(f"{lo}-{hi - 1}")
            result[lo - start : hi - start] = data

        if ranges:
            with ThreadPoolExecutor(2) as pool:
                list(pool.map(fill, ranges))
            self.transferred += sum(hi - lo for lo, hi in ranges)
        return bytes(result)


def read_selected(part, wanted, *, signal="input"):
    with (
        InputColumns(BASE + part, signal=signal) as raw,
        pa.PythonFile(raw, mode="r") as stream,
    ):
        fmt = ds.ParquetFileFormat()
        fragment = fmt.make_fragment(stream, file_size=raw.length)
        return fragment.to_table(
            columns=raw.columns,
            filter=ds.field("id").isin(list(wanted)),
            use_threads=False,
            fragment_scan_options=ds.ParquetFragmentScanOptions(pre_buffer=False),
        )


def run(shard, out):
    if not Path("/kaggle/working").is_dir():
        raise RuntimeError("Run only on Kaggle")
    val = Path("artifacts/v36/val")
    manifest = val / "val_manifest.csv"
    loc = json.loads((val / "locations.json").read_text())
    native = json.loads((val / "native_input_refs.json").read_text())["rows"]
    if (
        loc["dataset_revision"] != REV
        or loc["val_manifest_sha256"]
        != hashlib.sha256(manifest.read_bytes()).hexdigest()
    ):
        raise ValueError("Unexpected registration")
    allrows = list(csv.DictReader(manifest.open()))
    rows = [r for r in allrows if int(r["shard"]) == shard]
    if (
        len(rows) != 700
        or len({r["source_id"] for r in rows}) != 100
        or any(r["split"] != "val" for r in rows)
    ):
        raise ValueError("Unexpected source shard")
    folder = out / "inputs"
    folder.mkdir(parents=True, exist_ok=False)
    copied = {}
    markers = list(Path("/kaggle/input").rglob("v36_preserved.json"))
    if markers:
        (marker,) = markers
        previous = json.loads(marker.read_text())
        eligible = {r["sample_id"]: r for r in rows if r["sample_id"] not in native}
        if previous["shard"] != shard or not set(previous["files"]) <= eligible.keys():
            raise ValueError("Unexpected prior stage registration")
        for sid, expected in previous["files"].items():
            (f,) = marker.parent.rglob(sid + ".flac")
            payload = f.read_bytes()
            if hashlib.sha256(payload).hexdigest() != expected:
                raise ValueError("Prior input changed: " + sid)
            with sf.SoundFile(io.BytesIO(payload)) as wav:
                if (wav.frames, wav.channels, wav.samplerate) != (1323000, 2, 44100):
                    raise ValueError("Invalid preserved extent")
                audio = wav.read(dtype="float32", always_2d=True)
                if (
                    len(audio) != 1323000
                    or not np.isfinite(audio).all()
                    or not np.any(audio)
                ):
                    raise ValueError("Invalid preserved samples")
            (folder / (sid + ".flac")).write_bytes(payload)
            addr = loc["rows"][sid]
            copied[sid] = {
                "sample_id": sid,
                "source_id": eligible[sid]["source_id"],
                "sha256": expected,
                "frames": 1323000,
                "source_parquet": addr["parquet"],
                "shared_with_test": bool(addr["other_test_rows"]),
                "preserved_from": previous["previous_kernel"],
            }
    groups = defaultdict(list)
    for row in rows:
        sid = row["sample_id"]
        if sid not in native and sid not in copied:
            groups[loc["rows"][sid]["parquet"]].append(row)
    done = list(copied.values())
    unavailable = {}
    for idx, (part, batch) in enumerate(sorted(groups.items())):
        data, ids, digest = sidecar(int(Path(part).stem))
        wanted = {r["sample_id"]: r for r in batch}
        for sid, r in wanted.items():
            address = loc["rows"][sid]
            i = address["ordinal"]
            m = data[i]["meta"]
            if address["sidecar_sha256"] != digest or (
                ids[i],
                m["split"],
                str(m["source_id"]),
                m["prompt"],
            ) != (sid, "val", r["source_id"], r["prompt"]):
                raise ValueError("Val row identity or prompt changed: " + sid)
        try:
            table = read_selected(part, wanted)
        except RangeUnavailable as exc:
            unavailable[part] = str(exc)
            print("VAL RANGE UNAVAILABLE", part, str(exc), flush=True)
            continue
        selected = table.column("id").to_pylist()
        if set(selected) != set(wanted) or len(selected) != len(wanted):
            raise ValueError("Arrow returned a different set of IDs")
        for i, sid in enumerate(selected):
            cell = table.column("input_flac")[i].as_py()
            payload = cell["bytes"] if isinstance(cell, dict) else cell
            if table.column("input_sr")[i].as_py() != 44100:
                raise ValueError("Invalid native input sample rate")
            with sf.SoundFile(io.BytesIO(payload)) as wav:
                if (
                    wav.frames != 1323000
                    or wav.channels != 2
                    or wav.samplerate != 44100
                ):
                    raise ValueError("Invalid native input extent: " + sid)
                samples = wav.read(dtype="float32", always_2d=True)
                if not np.isfinite(samples).all() or not np.any(samples):
                    raise ValueError("Invalid or silent val input: " + sid)
            (folder / (sid + ".flac")).write_bytes(payload)
            done.append(
                {
                    "sample_id": sid,
                    "source_id": wanted[sid]["source_id"],
                    "sha256": hashlib.sha256(payload).hexdigest(),
                    "frames": 1323000,
                    "source_parquet": part,
                    "shared_with_test": bool(loc["rows"][sid]["other_test_rows"]),
                }
            )
        print("VAL INPUT", idx + 1, len(groups), len(done), flush=True)
    expected = {r["sample_id"] for r in rows} - native.keys()
    if unavailable or {r["sample_id"] for r in done} != expected:
        (out / "v36_val_hf_partial.json").write_text(
            json.dumps({"shard": shard, "unavailable": unavailable, "rows": done}, indent=2) + "\n"
        )
        raise RuntimeError(f"Incomplete val shard {shard}: {len(done)}/{len(expected)} HF inputs")
    result = {
        "shard": shard,
        "revision": REV,
        "isolated_inputs_expected": len(rows) - len(done),
        "rows": done,
    }
    (out / "v36_val_hf_inputs.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser()
    p.add_argument("--shard", type=int, required=True, choices=range(5))
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    run(a.shard, a.out)
