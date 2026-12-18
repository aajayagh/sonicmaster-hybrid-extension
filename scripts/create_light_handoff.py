"""Package existing handoff metadata and metrics without audio files."""
from pathlib import Path
import csv
import hashlib
import zipfile

root = Path('D:/SonicMaster_Reproducing')
source = root / 'run1400_handoff'
dest = root / 'run1400_handoff_light.zip'
prefix = 'run1400_handoff_light/'
exclude = {'README.md', 'FILE_MANIFEST.csv', 'download_sonicmaster.py',
           'package_existing.py', 'package_vrg_existing.py', 'finalize_handoff.py'}
files = sorted(p for p in source.rglob('*') if p.is_file() and p.suffix.lower() != '.wav'
               and not (p.parent == source and p.name in exclude))

def sha(p):
    h = hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()

original = (source / 'download_sonicmaster.py').read_text(encoding='utf-8')
portable = original.replace("ROOT=Path('D:/SonicMaster_Reproducing')\nSRC=ROOT/'artifacts/07_run1400'\nOUT=ROOT/'run1400_handoff/sonicmaster_wav'",
    "ROOT=Path(__file__).resolve().parent\nSRC=ROOT\nOUT=ROOT/'sonicmaster_wav'")
portable = portable.replace("SRC/'evaluation/audio_inventory.csv'", "SRC/'sonicmaster_wav/audio_inventory.csv'")
portable = portable.replace("token=Path('C:/Users/ADMIN/.kaggle/access_token.txt').read_text().strip()",
    "token=os.environ.get('KAGGLE_API_TOKEN') or (Path.home()/'.kaggle/access_token.txt').read_text().strip()")
assert portable != original and "D:/SonicMaster_Reproducing" not in portable
assert "SRC/'sonicmaster_wav/audio_inventory.csv'" in portable

readme = '''# SonicMaster 1,400-sample handoff — light package

This ZIP contains the existing manifest, inventory with SHA-256, inference locks, raw per-sample and per-shard metrics, Audiobox PQ and FAD-CLAP results, and the original post-hoc VRG pilot code/results. **No WAV files are included.** No inference or metric was rerun for this package.

## Get the 1,400 WAVs

The exact original WAVs are in four Kaggle kernel outputs:

- https://www.kaggle.com/code/aajayagh/sonicmaster-1400-infer-1
- https://www.kaggle.com/code/aajayagh/sonicmaster-1400-infer-2
- https://www.kaggle.com/code/aajayagh/sonicmaster-1400-infer-3
- https://www.kaggle.com/code/aajayagh/sonicmaster-1400-infer-4

Each kernel has 350 files at `batch350/audio/<sample_id>_sonicmaster.wav`. `manifest1400.csv` maps `execution_shard` 0–3 to kernel 1–4. They must be named `<sample_id>.wav` in `sonicmaster_wav/` for the handoff. `sonicmaster_wav/audio_inventory.csv` gives the expected SHA-256 of every output; check all downloaded WAVs against it. Original WAVs are PCM_16, 44.1 kHz stereo, 1,323,000 frames each.

To download and verify automatically, install Python `requests`, set your own `KAGGLE_API_TOKEN` environment variable (or place it in `~/.kaggle/access_token.txt`), then run `python download_sonicmaster.py` in this extracted folder. It fetches existing committed kernel outputs and verifies each file's SHA-256. Kaggle access to the kernels is required. The script is a portable copy of the original downloader; it contains no token.

## Contents and gaps

`FILE_MANIFEST.csv` lists every included payload file with size, SHA-256 and source in the full handoff. `download_receipt.json` and `FULL_HANDOFF_FILE_MANIFEST.csv` document the verified full package, including the omitted WAVs. `raw_metrics/evaluation/per_sample.csv` is the existing long-format metric table. A pre-existing wide `per_sample_metrics.csv` is **missing** and was not generated.

`compensation/README.md` explains the post-hoc blend/residual VRG pilot. Its 280 validation and 140 confirmation IDs do not overlap the 1,400 test IDs. All 60 pilot listening WAVs are omitted here; the original pilot score, PQ and FAD files remain. Pre-model compensation on the same 1,400 and its results are **missing**.

Full package with all original WAVs: `run1400_handoff.zip` (7,741,141,039 bytes), available from the sender if needed.
'''

rows = []
for p in files:
    rel = p.relative_to(source).as_posix()
    rows.append((rel, p.stat().st_size, sha(p), 'run1400_handoff/' + rel))
with (source / 'FILE_MANIFEST.csv').open(newline='', encoding='utf-8') as f:
    full_manifest = f.read()
for name, data in [('README.md', readme.encode()),
                   ('download_sonicmaster.py', portable.encode()),
                   ('FULL_HANDOFF_FILE_MANIFEST.csv', full_manifest.encode())]:
    rows.append((name, len(data), hashlib.sha256(data).hexdigest(), 'generated from full handoff'))
import io
buf = io.StringIO()
w = csv.writer(buf)
w.writerow(['relative_path', 'bytes', 'sha256', 'source'])
w.writerows(rows)
with zipfile.ZipFile(dest, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6, allowZip64=True) as z:
    for p in files:
        z.write(p, prefix + p.relative_to(source).as_posix())
    z.writestr(prefix + 'README.md', readme)
    z.writestr(prefix + 'download_sonicmaster.py', portable)
    z.writestr(prefix + 'FULL_HANDOFF_FILE_MANIFEST.csv', full_manifest)
    z.writestr(prefix + 'FILE_MANIFEST.csv', buf.getvalue())
with zipfile.ZipFile(dest) as z:
    assert not any(n.lower().endswith('.wav') for n in z.namelist())
    assert len(z.namelist()) == len(rows) + 1
print(f'{dest}\nbytes={dest.stat().st_size}\nentries={len(rows)+1}\nwavs=0')
