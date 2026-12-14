"""Assemble and check synthetic reporting QA without mounting private resources."""
import hashlib
import json
from pathlib import Path

from scripts.extension.v5_c3_jobs import MODELS

from .build_recovery import stats
from .build_val import R
from .package import pack
from .remote import CACHE, OWNER, PRIMARY, check
from .roster import require
from .verify_panel import load

SLUG = 'sc203-v37-followupqa-r1'


def contents():
    paths = [*MODELS, 'scripts/v36/inference.py', 'scripts/v36/dev_infer.py', 'scripts/v36/summarize_scores.py']
    paths += ['scripts/extension/' + k + '.py' for k in ('v5_c3_jobs', 'v5_c3_validation', 'v5_b6_jobs')]
    paths += ['scripts/v37/' + k + '.py' for k in
              ('worker', 'summary', 'export', 'paired', 'confirm', 'roster', 'm2tail', 'm3', 'long',
               'c5_report', 'followupqa')]
    extra = {**stats(), 'A1.json': b'{}', 'env.json': b'{}'}
    for name in ('protocol_M3_report.json', 'protocol_C5_report.json'):
        extra[name] = (R/name).read_bytes()
    hashes = {k: hashlib.sha256(v).hexdigest() for k, v in
              {**{k: Path(k).read_bytes() for k in paths}, **extra}.items()}
    return paths, extra, hashes


def verify(data):
    expected = {f'm3_{metric}_{group}' for metric in ('same_policy', 'ratio_of_sums')
                for group in ('all', 'reverb')}
    expected.update('c5_source_groups_' + k for k in ('all', 'real', 'clip', 'bright'))
    expected.update(['boundary_4s', 'boundary_20s', 'reverb_fixed_decisions'])
    require(data['synthetic_only'] is True and sorted(data['tests']) == sorted(expected), 'QA cases changed')
    # The timing code was added after the boundary tests. Check the original payload
    # against its receipt, and keep every function used in those tests byte-identical.
    from .confirm_contract import digest
    from .confirm_dispatch import unbundle
    source = CACHE/'packages'/SLUG/'kernel.py'
    receipt = load(CACHE/'receipts'/SLUG)
    require(digest(source) == receipt['job_sha'], 'QA submission changed')
    files = unbundle(source)
    require(json.loads(files.pop('qa_files.json')) == data['files'], 'QA manifest differs')
    require(data['files'] == {k: hashlib.sha256(v).hexdigest() for k, v in files.items()}, 'QA package drift')
    current = contents()[2]
    name = 'scripts/v37/long.py'
    require(Path(name).read_bytes().split(b'def main():')[0] == files[name].split(b'def main():')[0],
            'Long-track boundary logic changed')
    changed = {k for k in current.keys() | files.keys() if current.get(k) != data['files'].get(k)}
    require(changed <= {name}, 'QA dependencies changed')


def main():
    check()
    require(OWNER == PRIMARY, 'Main account only')
    require(not any((CACHE/d/SLUG).exists() for d in ('packages', 'receipts')), 'Existing QA package')
    paths, extra, hashes = contents()
    extra['qa_files.json'] = json.dumps(hashes).encode()
    folder = pack(SLUG, 'scripts.v37.followupqa', paths, extra)
    meta = load(folder/'kernel-metadata.json')
    require(meta['is_private'] and not any(meta[k] for k in
            ('enable_gpu', 'enable_tpu', 'enable_internet', 'kernel_sources', 'competition_sources', 'dataset_sources')),
            'Unexpected QA capability')


if __name__ == '__main__':
    main()
