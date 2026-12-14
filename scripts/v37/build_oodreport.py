"""Private CPU-only tabulation. Use only score files from the one authorized Medley run."""
import hashlib
import json
from math import isclose, isfinite
from pathlib import Path

from .build_recovery import stats
from .build_val import R
from .confirm_contract import validate_lock
from .independent_access import MEDLEY_JOB, MEDLEY_LEASE
from .package import pack
from .remote import CACHE, CONFIRM_READER, OWNER, PRIMARY, check
from .roster import fingerprint, registered, require
from .verify_diagnostics import check_interval
from .verify_panel import load, sha

SLUG = 'sc203-v37-oodreport-r1'


def inputs(root):
    spec = load(root/'protocol_medley_report.json')
    result = root/'medley/result.json'
    original = load(result)
    require(validate_lock(root) == original['candidate'] and spec['candidate'] == sha(root/'candidate.json'),
            'The Medley candidate changed')
    require(spec['job'] == MEDLEY_JOB and sha(result) == spec['result'], 'Unexpected aggregate')
    manifest = Path('artifacts/v36/medley/sample_manifest.json')
    rows = registered('medley', root/'external', manifest)
    require(sha(manifest) == spec['manifest'] and spec['sample'] ==
            [[r['sample_id'], r['source_id']] for r in rows], 'Different songs or clips')
    require(fingerprint(rows) == original['ordered_ids'] == spec['ordered_ids'], 'Medley order changed')
    receipt = load(CACHE/'receipts'/MEDLEY_JOB)
    require(receipt['ref'] == CONFIRM_READER+'/'+MEDLEY_JOB and
            receipt['job_sha'] == load(root/'medley_route.json')['sha256'], 'Wrong study receipt')
    require(load(MEDLEY_LEASE/'closed.json')['can_read'] is False, 'Medley access not closed')
    src = CACHE/'pull'/MEDLEY_JOB/'medley'
    require(sha(src/'result.json') == spec['result'], 'Unexpected cached result')
    files = {k: (src/k).read_bytes() for k in ('pq.json', 'spectral.json', 'embeddings.npz', 'result.json')}
    files['protocol_medley_report.json'] = (root/'protocol_medley_report.json').read_bytes()
    files.update(stats())
    for path in ('scripts/v37/oodreport.py', 'scripts/v37/paired.py', 'scripts/v36/summarize_scores.py'):
        files[path] = Path(path).read_bytes()
    return files, {k: hashlib.sha256(v).hexdigest() for k, v in files.items()}


def verify_report(root, report):
    spec = load(root/'protocol_medley_report.json')
    require(report['scope'] == spec['limitations'] and report['inputs'] == inputs(root)[1],
            'Medley reporting scope or inputs changed')
    original = load(root/'medley/result.json')
    pooled = report['pooled']
    require((pooled['sources'], pooled['clips'], pooled['seed'], pooled['draws']) == (2, 16, 42, 10000),
            'Invalid two-source sample')
    require(set(report['songs']) == {s for _, s in spec['sample']}, 'Missing song')
    metrics = set(spec['metrics'])
    for panel in [pooled, *report['songs'].values()]:
        require(set(panel['systems']) == set(spec['arms']), 'Unexpected systems')
        for row in panel['systems'].values():
            require(set(row) == metrics and all(map(isfinite, row.values())), 'Invalid measurement')
    for song in report['songs'].values():
        require(song['clips'] == 8 and set(song['candidate_minus_A0']) == metrics, 'Wrong song size')
        for key, value in song['candidate_minus_A0'].items():
            require(isclose(value, song['systems']['candidate'][key] - song['systems']['A0'][key],
                            rel_tol=0, abs_tol=1e-10), 'Wrong descriptive contrast')
    for arm, row in original['systems'].items():
        require(all(isclose(pooled['systems'][arm][k], v, rel_tol=0, abs_tol=1e-6) for k, v in row.items()),
                'Pooled result differs from original')
    require(set(pooled['paired_contrasts']) == {'_minus_'.join(p) for p in spec['contrasts']}, 'Wrong contrasts')
    for a, b in spec['contrasts']:
        contrast = pooled['paired_contrasts'][a + '_minus_' + b]
        require(set(contrast) == metrics, 'Missing paired metric')
        for key, measure in contrast.items():
            check_interval(measure)
            require(isclose(measure['estimate'], pooled['systems'][a][key] - pooled['systems'][b][key],
                            rel_tol=0, abs_tol=1e-10), 'Wrong paired direction or value')
            require(measure['valid_draws'] == 10000, 'Missing paired draws')


def main():
    check()
    require(OWNER == PRIMARY, 'Use primary account for the private summary')
    require(not any((CACHE/k/SLUG).exists() for k in ('receipts', 'packages')), 'Existing summary')
    files, hashes = inputs(R)
    files['report_inputs.json'] = json.dumps(hashes).encode()
    folder = pack(SLUG, 'scripts.v37.oodreport', extra=files)
    meta = load(folder/'kernel-metadata.json')
    require(meta['is_private'] and not any(meta[k] for k in
            ('enable_gpu', 'enable_tpu', 'enable_internet', 'kernel_sources', 'competition_sources', 'dataset_sources')),
            'Unexpected resources')


if __name__ == '__main__':
    main()
