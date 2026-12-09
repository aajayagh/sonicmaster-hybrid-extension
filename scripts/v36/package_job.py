"""Build a self-contained, reviewable Kaggle entry point from an explicit file list."""

import argparse
import base64
import json
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def build(owner, slug, title, entry, files, args, datasets=(), kernels=(), gpu=False, *, package_root=None):
    package = (package_root or ROOT / ".git/v36-packages") / owner / slug
    package.mkdir(parents=True, exist_ok=True)
    payload = {}
    for name in [entry, *files]:
        source = (ROOT / name).resolve()
        if (
            not source.is_relative_to(ROOT)
            or name.startswith(".")
            or source.suffix not in (".py", ".json", ".csv")
        ):
            raise ValueError(f"Unsupported package member {name}")
        # The official validation CSV is hashed with its original CRLF line endings.
        payload[name] = source.read_bytes().decode("utf-8")
    encoded = base64.b64encode(zlib.compress(json.dumps(payload).encode(), 9)).decode()
    code = f"""import base64, json, os, runpy, sys, zlib
from pathlib import Path
root = Path("/kaggle/temp/sc203_v36")
root.mkdir(parents=True, exist_ok=True)
for name, data in json.loads(zlib.decompress(base64.b64decode({encoded!r}))).items():
    p = root / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data.encode("utf-8"))
os.chdir(root)
sys.path.insert(0, str(root))
sys.argv = [{entry!r}, *{args!r}]
runpy.run_path({entry!r}, run_name="__main__")
"""
    (package / "kernel.py").write_text(code)
    meta = {
        "id": f"{owner}/{slug}",
        "title": title,
        "code_file": "kernel.py",
        "language": "python",
        "kernel_type": "script",
        "is_private": "true",
        "enable_gpu": str(gpu).lower(),
        "enable_tpu": "false",
        "enable_internet": "true",
        "competition_sources": [],
        "dataset_sources": list(datasets),
        "kernel_sources": list(kernels),
        "model_sources": [],
    }
    if gpu:
        meta["machine_shape"] = "NvidiaTeslaT4"
    (package / "kernel-metadata.json").write_text(json.dumps(meta, indent=2))
    print(package)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("owner")
    p.add_argument("slug")
    p.add_argument("title")
    p.add_argument("entry")
    p.add_argument("--file", action="append", default=[])
    p.add_argument("--dataset", action="append", default=[])
    p.add_argument("--kernel", action="append", default=[])
    p.add_argument("--gpu", action="store_true")
    p.add_argument("--arguments", type=json.loads, default=[])
    a = p.parse_args()
    build(
        a.owner,
        a.slug,
        a.title,
        a.entry,
        a.file,
        a.arguments,
        a.dataset,
        a.kernel,
        a.gpu,
    )
