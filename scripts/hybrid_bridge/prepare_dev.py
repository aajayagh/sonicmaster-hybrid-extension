"""Stage the two authorized Kaggle ZIPs, using only names and hashes in the Dev manifest."""

import argparse
from pathlib import Path
from zipfile import ZipFile

from .assets import sha
from .evaluate import cohort


def stage(archives, out):
    out.mkdir(parents=True, exist_ok=True)
    checked = 0
    for role in ["inputs", "a0"]:
        expected = {}
        for row in cohort():
            for key in ["input", "clean"] if role == "inputs" else ["A0"]:
                stem = row["source_id" if key == "clean" else "sample_id"]
                name = f"{stem}_{key}.wav"
                if expected.setdefault(name, row["sha256"][key]) != row["sha256"][key]:
                    raise ValueError(f"Conflicting hashes for {name}")
        with ZipFile(archives / f"sc203-v36-dev280-{role}.zip") as package:
            files = {}
            for info in package.infolist():
                name = Path(info.filename).name
                if name in expected:
                    if name in files or info.file_size > 16 * 1024**2:
                        raise ValueError(f"Unexpected archive entry for {name}")
                    files[name] = info
            if files.keys() != expected.keys():
                raise ValueError(
                    f"Missing files in {role}: {sorted(expected.keys() - files.keys())[:3]}"
                )
            for name, digest in expected.items():
                data = package.read(files[name])
                if sha(data) != digest:
                    raise ValueError(f"Wrong content for {name}")
                path = out / name
                if path.exists():
                    if sha(path.read_bytes()) != digest:
                        raise ValueError(f"Refusing to overwrite {path}")
                else:
                    with path.open("xb") as f:
                        f.write(data)
                checked += 1
    return checked


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archives", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path)
    args = p.parse_args()
    print("Verified WAV files:", stage(args.archives, args.out))
