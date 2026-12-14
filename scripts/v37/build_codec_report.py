"""Package a measurement-only reducer after full parity. Never attach a dataset or model."""
import hashlib
import json
from math import isclose, isfinite
from pathlib import Path

from .build_recovery import stats
from .build_val import R
from .package import pack
from .remote import CACHE, OWNER, PRIMARY, check
from .roster import require
from .verify_diagnostics import check_interval, verify_codec
from .verify_panel import load

SLUG = 'sc203-v37-codec-report-r1'


def inputs(root):
    folder = root/'codec0'
    require(load(folder/'codec_parity.json')['passed'] and not (folder/'failed_parity.json').exists(),
            'No full codec parity')
    paths = {n: folder/n for n in ['codec.csv', 'result.json', 'codec_parity.json']}
    verify_codec(root, paths, load(root/'c3b/pq.json')['ids'])
    files = {k: paths[k].read_bytes() for k in ('codec.csv', 'result.json')}
    files['protocol_diagnostics.json'] = (root/'protocol_diagnostics.json').read_bytes()
    files['protocol_codec_report.json'] = (root/'protocol_codec_report.json').read_bytes()
    require(load(root/'protocol_codec_report.json')['worker'] ==
            load(CACHE/'receipts/sc203-v37-codec0-r3')['job_sha'], 'Different codec run')
    files.update(stats())
    for path in ('scripts/v37/codec_report.py', 'scripts/v36/summarize_scores.py'):
        files[path] = Path(path).read_bytes()
    hashes = {k: hashlib.sha256(v).hexdigest() for k, v in files.items()}
    return files, hashes


def verify_report(root, data):
    require(data['inputs'] == inputs(root)[1], 'Codec measurements or code changed')
    previous = load(root/'codec0/result.json')['groups']
    require(set(data['groups']) == set(previous) == {'all', 'a0_win'}, 'Unexpected codec groups')
    for name, group in data['groups'].items():
        raw = previous[name]
        require((group['sources'], group['clips'], group['seed'], group['draws']) ==
                (raw['sources'], raw['clips'], 42, 10000), 'Changed codec sample')
        require(group['original_percentile'] == raw['ci95'] and
                isclose(group['relative_improvement']['estimate'], raw['reduction'], abs_tol=1e-12, rel_tol=0),
                'Inconsistent codec comparison')
        require(set(group['loss']) == {'X', 'S', 'T'}, 'Missing codec control')
        sensitivity = group['leave_source_out']
        require(len(sensitivity) == group['sources'] and all(map(isfinite, sensitivity.values())),
                'Missing codec source sensitivity')
        require(set(group['pre_export']) == {'N', 'S', 'T'}, 'Missing float evidence')
        summaries = []
        for row in group['pre_export'].values():
            require(all(0 <= row[k] <= raw['clips'] for k in ('above_one', 'at_lag_limit')), 'Invalid counts')
            summaries.extend(row[k] for k in ('peak', 'phase_cosine', 'abs_lag_samples'))
        for effect in [group['relative_improvement'], group['T_minus_S'], *group['loss'].values(), *summaries]:
            check_interval(effect)
            require(effect['method'] == 'paired source BCa' and effect['valid_draws'] == 10000,
                    'Unexpected uncertainty estimate')


def main():
    check()
    require(OWNER == PRIMARY, 'Use the main private account')
    require(not any((CACHE/k/SLUG).exists() for k in ('receipts', 'packages')), 'Existing codec reducer')
    files, hashes = inputs(R)
    files['codec_inputs.json'] = json.dumps(hashes).encode()
    folder = pack(SLUG, 'scripts.v37.codec_report', extra=files)
    meta = load(folder/'kernel-metadata.json')
    require(meta['is_private'] and not any(meta[k] for k in
            ('enable_gpu', 'enable_tpu', 'enable_internet', 'kernel_sources', 'competition_sources', 'dataset_sources')),
            'Unexpected codec resources')


if __name__ == '__main__':
    main()
