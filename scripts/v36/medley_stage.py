"""Recreate the original 30-second Sample crops and extended degradations on Kaggle."""

import argparse
import hashlib
import io
import json
import math
import tarfile
from pathlib import Path

import numpy as np
import requests
import soundfile as sf
from scipy.signal import resample_poly

from scripts.v36.medley_cases import CASES, RATE, degrade, load, save_audio

URL = "https://zenodo.org/records/1438309/files/MedleyDB_Sample.tar.gz"
SIZE = 415502011
MD5 = "dbb5b4ff5122233915d04cab4486ead1"
NAMES = {"LizNelson_Rainfall", "Phoenix_ScotchMorris"}
FRAMES = 30 * RATE


def download(path):
    if not path.is_file():
        with requests.Session() as http, path.open("xb") as f:
            for start in range(0, SIZE, 4 << 20):
                end = min(SIZE - 1, start + (4 << 20) - 1)
                for attempt in range(3):
                    try:
                        with http.get(
                            URL,
                            params={"r": f"{start}-{end}"},
                            headers={"Range": f"bytes={start}-{end}"},
                            stream=True,
                            timeout=(20, 90),
                        ) as response:
                            response.raise_for_status()
                            if response.status_code == 200 and start == 0:
                                for block in response.iter_content(1 << 20):
                                    f.write(block)
                                return
                            if (
                                response.headers.get("Content-Range")
                                != f"bytes {start}-{end}/{SIZE}"
                            ):
                                raise ValueError("Unexpected archive byte range")
                            data = response.content
                            if len(data) != end - start + 1:
                                raise ValueError("Incomplete archive range")
                        break
                    except (ValueError, requests.RequestException):
                        if attempt == 2:
                            raise
                f.write(data)


def prepare(out, full=None):
    if not Path("/kaggle/working").is_dir():
        raise RuntimeError("Run on Kaggle")
    cache = Path("/kaggle/temp/v36-medley-sample.tar.gz")
    download(cache)
    with cache.open("rb") as stream:
        if hashlib.file_digest(stream, "md5").hexdigest() != MD5:
            raise ValueError("Zenodo Sample differs from the original archive")
    (out / "clean").mkdir(parents=True, exist_ok=False)
    (out / "input").mkdir()
    sources = []
    with tarfile.open(cache, "r:gz") as archive:
        for member in archive:
            name = Path(member.name).name.removesuffix("_MIX.wav")
            if (
                not member.isfile()
                or name not in NAMES
                or not member.name.endswith("_MIX.wav")
            ):
                continue
            with (
                archive.extractfile(member) as stream,
                sf.SoundFile(io.BytesIO(stream.read())) as wav,
            ):
                n = round(FRAMES * wav.samplerate / RATE)
                start = (wav.frames - n) // 2
                wav.seek(start)
                raw = wav.read(n, dtype="float32", always_2d=True)
                rate = wav.samplerate
            if raw.shape[1] == 1:
                raw = np.repeat(raw, 2, axis=1)
            if rate != RATE:
                gcd = math.gcd(RATE, rate)
                raw = resample_poly(raw, RATE // gcd, rate // gcd, axis=0)
            raw = raw[:FRAMES]
            raw *= 0.85 / max(float(np.max(np.abs(raw))), 1e-8)
            intermediate = Path("/kaggle/temp") / (name + "_sample_clean.wav")
            save_audio(intermediate, raw)
            sources.append(
                (
                    name,
                    intermediate,
                    {
                        "archive": URL,
                        "md5": MD5,
                        "member": member.name,
                        "start": start,
                        "source_rate": rate,
                    },
                )
            )
    if {s[0] for s in sources} != NAMES:
        raise ValueError("Missing or duplicate Sample mixes")
    if full:
        provenance = json.loads((full / "provenance.json").read_text())
        if len(provenance) != 3:
            raise ValueError("Expected three original source_mixes")
        sources.extend((r["name"], full / (r["name"] + ".wav"), r) for r in provenance)
    rows = []
    for name, path, provenance in sources:
        raw, sr = sf.read(path, dtype="float32", always_2d=True)
        if raw.shape != (30 * sr, 2):
            raise ValueError(f"Unexpected crop for {name}")
        if sr != RATE:
            g = math.gcd(RATE, sr)
            raw = resample_poly(raw, RATE // g, sr // g, axis=0)
        raw = raw[:FRAMES]
        raw *= 0.65 / float(np.max(np.abs(raw)))
        clean = out / "clean" / (name + ".wav")
        save_audio(clean, raw)
        x = load(clean, FRAMES)
        for case, (tags, prompt) in CASES.items():
            sid = f"{name}_{case}"
            y, operations = degrade(x, tags)
            degraded = out / "input" / (sid + ".wav")
            save_audio(degraded, y)
            rows.append(
                {
                    "sample_id": sid,
                    "source_id": name,
                    "case": case,
                    "frames": FRAMES,
                    "degradations": tags,
                    "prompt": prompt,
                    "operations": operations,
                    "source": provenance,
                    "sha256": {
                        "input": hashlib.sha256(degraded.read_bytes()).hexdigest(),
                        "clean": hashlib.sha256(clean.read_bytes()).hexdigest(),
                    },
                }
            )
    if len({r["sample_id"] for r in rows}) != 8 * (5 if full else 2):
        raise ValueError("Incomplete MedleyDB cases")
    (out / "manifest.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n"
    )
    print("MEDLEY", len(sources), "sources", len(rows), "clips", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--full", type=Path)
    a = p.parse_args()
    prepare(a.out, a.full)
