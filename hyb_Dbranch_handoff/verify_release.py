"""Validate the files and checkpoint identity without loading PyTorch."""
import hashlib,json
from pathlib import Path
root=Path(__file__).resolve().parent
manifest=json.loads((root/'SHA256SUMS.json').read_text())
for path,want in manifest.items():
 p=root/path
 assert p.is_file(),f'Missing {path}'
 assert hashlib.sha256(p.read_bytes()).hexdigest()==want,f'Mismatch {path}'
for e in json.loads((root/'weights/manifest.json').read_text())['weights']:
 p=root/e['file']
 assert p.stat().st_size==e['bytes']
 assert hashlib.sha256(p.read_bytes()).hexdigest()==e['sha256']
print(f'PASS: {len(manifest)} file checksums; six original weights verified.')
