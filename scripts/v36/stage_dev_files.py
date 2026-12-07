"""Transfer only explicitly registered Dev WAVs, with a SHA check on every file."""

import argparse
import contextlib
import hashlib
import io
import json
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PureWindowsPath

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "artifacts/10_extension/v4/matched_dev_recheck/manifest.json"
OWNERS = {
    "s01": "tietietie",
    "s02": "sirvesta128",
    "s04": "lquangnhtt",
    "s05": "aajayagh",
    "s06": "tietietie",
    "s07": "sirvesta128",
    "s08": "mnhcutephoomaique",
    "s09": "lquangnhtt",
    "s10": "aajayagh",
    "s12": "mnhcutephoomaique",
    "s13": "mnhcutephoomaique",
    "s14": "lquangnhtt",
    "s15": "aajayagh",
    "s16": "tietietie",
}
sys.path.insert(
    0,
    str(
        Path.home() / "Documents/ChatGPT/sc203/.worktrees/research-v5-panel/scripts/v24"
    ),
)
from kaggle_access import authenticate


def rows(parity):
    protocol = json.loads(
        (ROOT / "artifacts/v36/blind_prompt/protocol.json").read_text()
    )
    if (
        hashlib.sha256(MANIFEST.read_bytes()).hexdigest()
        != protocol["dev_manifest_sha256"]
    ):
        raise ValueError("Unexpected Dev manifest")
    items = sorted(json.loads(MANIFEST.read_text()), key=lambda r: r["sample_id"])
    if len(items) != 280 or len({r["source_id"] for r in items}) != 40:
        raise ValueError("Unexpected Dev cohort")
    return items[:10] if parity else items


def fetch(owner, parity):
    files = {}
    for row in rows(parity):
        original = PureWindowsPath(row["paths"]["A0"])
        shard = original.parts[original.parts.index("jobs") + 1]
        if owner != OWNERS[shard]:
            continue
        kind = "recover" if shard == "s12" else "auto"
        ref = f"{owner}/sonicmaster-7000-{kind}-{shard}-inputs"
        for arm in ("clean", "input"):
            name = PureWindowsPath(row["paths"][arm]).name
            if name != (
                row["source_id"] + "_clean.wav"
                if arm == "clean"
                else row["sample_id"] + "_input.wav"
            ):
                raise ValueError("Unexpected archive member")
            files[name] = (ref, row["sha256"][arm])
    with (
        contextlib.redirect_stdout(io.StringIO()),
        contextlib.redirect_stderr(io.StringIO()),
    ):
        api = authenticate(owner)
    dest = ROOT / ".git/v36-transfer/dev"
    dest.mkdir(parents=True, exist_ok=True)

    def transfer(item):
        if (ROOT / "STOP").is_file() or shutil.disk_usage(ROOT).free < 50_000_000_000:
            raise RuntimeError("V36 hard stop")
        name, (ref, expected) = item
        out = dest / name
        if not out.is_file():
            api.dataset_download_file(
                ref, "stage/run7000_stage/audio/" + name, path=str(dest), quiet=True
            )
        if (
            not out.is_file()
            or hashlib.sha256(out.read_bytes()).hexdigest() != expected
        ):
            raise ValueError(f"Missing or mismatched Dev audio: {name}")
        return name

    with ThreadPoolExecutor(3) as ex:
        n = sum(1 for _ in ex.map(transfer, files.items()))
    print(owner, n, "registered Dev files verified", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("owner", choices=sorted(set(OWNERS.values())))
    p.add_argument("--parity", action="store_true")
    a = p.parse_args()
    fetch(a.owner, a.parity)
