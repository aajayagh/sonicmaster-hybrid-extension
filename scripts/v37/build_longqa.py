"""Build and verify one offline, synthetic CPU check of the long-track summary."""
import hashlib
import json
from pathlib import Path

from .build_recovery import stats
from .build_val import R
from .package import pack
from .remote import CACHE, OWNER, PRIMARY, check
from .roster import require
from .verify_panel import load, sha

SLUG = 'sc203-v37-longqa-r1'
PROTOCOL = 'protocol_long_report.json'
CASES = ['rtf', 'v5_rtf', 'u_p90_minus_p10', 'paired_seams', 'order', 'undefined_phase', 'duplicate_rejected']


def contents(root):
    spec = load(root/PROTOCOL)
    require(all(sha(root/p) == v for p, v in spec['inputs'].items()), 'Long-track reporting inputs changed')
    files = {PROTOCOL: (root/PROTOCOL).read_bytes(), **stats()}
    for name in ('scripts/v37/long_report.py', 'scripts/v37/longqa.py', 'scripts/v36/summarize_scores.py'):
        files[name] = Path(name).read_bytes()
    return files, {k: hashlib.sha256(v).hexdigest() for k, v in files.items()}


def verify(root, data):
    require(data['synthetic_only'] is True and data['tests'] == CASES, 'Incomplete long-track QA')
    require(data['files'] == contents(root)[1], 'Long-track QA inputs changed')


def main():
    check()
    require(OWNER == PRIMARY, 'Use primary account for summary QA')
    require(not any((CACHE/d/SLUG).exists() for d in ('receipts', 'packages')), 'Existing QA package')
    files, hashes = contents(R)
    files['qa_files.json'] = json.dumps(hashes, sort_keys=True).encode()
    folder = pack(SLUG, 'scripts.v37.longqa', extra=files)
    meta = load(folder/'kernel-metadata.json')
    require(meta['is_private'] and not any(meta[k] for k in
            ('enable_gpu', 'enable_tpu', 'enable_internet', 'kernel_sources', 'competition_sources', 'dataset_sources')),
            'Unexpected QA capability')


if __name__ == '__main__':
    main()
