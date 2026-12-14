"""Check C5 cohort, provenance and consistency of already computed Kaggle outputs."""
from math import isclose, isfinite
from re import fullmatch

from .confirm_contract import validate_lock
from .roster import fingerprint, registered, require
from .verify_diagnostics import check_interval
from .verify_panel import load, sha


def check_groups(groups, result, protocol):
    arms = set(protocol['systems'])
    metrics = set(protocol['metrics'])
    contrasts = {'_minus_'.join(pair) for pair in protocol['contrasts']}
    require(groups.keys() == protocol['groups'].keys(), 'Missing C5 group')
    for label, count in protocol['groups'].items():
        group = groups[label]
        require((group['clips'], group['sources'], group['draws'], group['seed']) ==
                (count, count, 10000, 42), 'Wrong C5 source count or resampling')
        require(set(group['systems']) == arms, 'Wrong C5 systems')
        for arm, row in group['systems'].items():
            require(set(row) == metrics and all(map(isfinite, row.values())), 'Invalid C5 measurement')
            if label == 'all':
                require(all(isclose(row[k], result['systems'][arm][k], rel_tol=0, abs_tol=1e-6)
                            for k in metrics), 'Pooled C5 estimate changed')
        require(set(group['paired_contrasts']) == contrasts, 'Incomplete C5 contrasts')
        for row in group['paired_contrasts'].values():
            require(set(row) == metrics, 'Incomplete C5 effects')
            for effect in row.values():
                check_interval(effect)
                require(effect['valid_draws'] == 10000, 'Incomplete resampling')
        require(set(group['diagnostics']) == set(protocol['diagnostics']), 'Missing C5 diagnostics')
        for item in group['diagnostics'].values():
            check_interval(item['mean'])
            lower, median, upper = item['p10_p50_p90']
            require(0 <= lower <= median <= upper <= 1 and 0 <= item['mean']['estimate'] <= 1,
                    'Invalid C5 distribution')


def verify_c5(root, files):
    paths = {p.name: p for p in files}
    require(len(files) == 2 and set(paths) == {'result.json', 'paired.json'}, 'Incomplete C5 bundle')
    result, report = load(paths['result.json']), load(paths['paired.json'])
    cfg = root/'protocol_C5_report.json'
    protocol = load(cfg)
    require(result['candidate'] == validate_lock(root), 'C5 candidate changed')
    require(report['protocol'] == sha(cfg) == result['build']['pinned_inputs']['c5_report'],
            'C5 summaries used different protocols')
    require(report['result'] == sha(paths['result.json']), 'Different C5 result')
    require(all(sha(root/k) == v for k, v in protocol['inputs'].items()), 'C5 input changed')
    require(set(report['measurements']) == {'pq.json', 'spectral.json', 'embeddings.npz'} and
            all(fullmatch('[0-9a-f]{64}', v) for v in report['measurements'].values()), 'Bad score hashes')
    rows = registered('c5', root/'external', None)
    require(result['ordered_ids'] == fingerprint(rows) and
            [d['id'] for d in result['diagnostics']] == [r['sample_id'] for r in rows], 'C5 roster changed')
    check_groups(report['groups'], result, protocol)
