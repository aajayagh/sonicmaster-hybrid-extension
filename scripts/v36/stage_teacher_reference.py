"""Read individual historical A0 WAVs for allowlisted Dev IDs only."""

import argparse
import contextlib
import hashlib
import io
import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import PureWindowsPath

import requests
from stage_dev_files import ROOT, OWNERS, authenticate, rows
from kaggle_access import output_pages

RECOVER = {
    "s07": "lquangnhtt/sonicmaster-7000-recover-s07",
    "s02": "aajayagh/sonicmaster-7000-recovery-s02",
    "s12": "mnhcutephoomaique/sonicmaster-7000-recover-s12",
}


def fetch(owner, parity):
    root = ROOT / ".git/v36-transfer/a0"
    root.mkdir(parents=True, exist_ok=True)
    targets = {}
    for row in rows(parity):
        parts = PureWindowsPath(row["paths"]["A0"]).parts
        shard = parts[parts.index("jobs") + 1]
        archives = [RECOVER[shard]] if shard in RECOVER else []
        archives.append(f"{OWNERS[shard]}/sonicmaster-7000-auto-{shard}")
        sid = row["sample_id"]
        for ref in archives:
            if ref.split("/")[0] == owner:
                targets.setdefault(ref, {})[
                    f"run7000_production/audio/{sid}_sonicmaster.wav"
                ] = (sid, row["sha256"]["A0"])
    with (
        contextlib.redirect_stdout(io.StringIO()),
        contextlib.redirect_stderr(io.StringIO()),
    ):
        api = authenticate(owner)
    visible = {k.ref for k in api.kernels_list(mine=True, search="7000", page_size=100)}
    for ref, wanted in targets.items():
        if ref not in visible:
            continue
        entries = []
        for pg in output_pages(api, ref):
            entries.extend(
                (f.url, *wanted[f.file_name]) for f in pg.files if f.file_name in wanted
            )

        def download(entry):
            url, sid, expected = entry
            if (ROOT / "STOP").is_file() or shutil.disk_usage(
                ROOT
            ).free < 50_000_000_000:
                raise RuntimeError("V36 hard stop")
            p = root / (sid + "_A0.wav")
            if p.exists() and hashlib.sha256(p.read_bytes()).hexdigest() == expected:
                return
            with requests.get(url, timeout=(15, 90), stream=True) as r:
                if r.status_code != 200:
                    raise RuntimeError("Archived WAV unavailable: " + sid)
                data = r.content
            if hashlib.sha256(data).hexdigest() != expected:
                raise ValueError("A0 hash differs: " + sid)
            p.write_bytes(data)

        with ThreadPoolExecutor(3) as ex:
            list(ex.map(download, entries))
        print(ref, len(entries), "verified allowlisted A0 WAVs", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("owner", choices=sorted(set(OWNERS.values())))
    p.add_argument("--parity", action="store_true")
    a = p.parse_args()
    fetch(a.owner, a.parity)
