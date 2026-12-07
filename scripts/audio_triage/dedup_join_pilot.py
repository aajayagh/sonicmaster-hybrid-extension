"""Replace verified duplicate join-pilot audio with NTFS hard links."""
import hashlib
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / 'artifacts/09_join_pilot'


def digest(path):
    with path.open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def main():
    combined = ROOT / 'combined12/join_smoke'
    copies = 0
    freed = 0
    for name in ('download', 'download_remaining10'):
        source = ROOT / name / 'join_smoke'
        for original in sorted([*source.glob('*.npz'), *(source/'audio').glob('*.wav')]):
            target = combined / original.relative_to(source)
            if not target.is_file() or os.path.samefile(original, target):
                continue
            size = original.stat().st_size
            if target.stat().st_size != size or digest(original) != digest(target):
                continue
            temp = target.with_name(target.name+'.dedup-link')
            os.link(original, temp)
            os.replace(temp, target)
            assert os.path.samefile(original, target)
            copies += 1
            freed += size
            if copies % 50 == 0:
                print(copies, flush=True)
    print(f'Linked {copies} paths, reclaimed {freed} bytes', flush=True)


if __name__ == '__main__':
    main()
