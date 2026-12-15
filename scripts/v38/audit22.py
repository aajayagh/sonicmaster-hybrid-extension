"""Validate receipt bindings, domains and interpretation of the paired stereo analysis."""
import math
import re
from . import round22
from .audit import require
from .common import digest, read
from .screen_offline import preserve


def verify_interval(item, n, fraction):
    require(item['valid_draws'] == 10000 and item['omissions'] == n, 'incomplete resampling')
    require(item['method'] == 'paired source BCa' and type(item['constant']) is bool, 'interval method')
    numbers = [item[k] for k in ('estimate', 'omit_min', 'omit_max')]
    require(numbers[1] <= numbers[2], 'invalid omission range')
    if item['ci95'] is not None:
        low, high = item['ci95']
        require(low <= high, 'inverted interval')
        numbers.extend([low, high])
    require(all(math.isfinite(x) for x in numbers), 'nonfinite result')
    if fraction:
        require(min(numbers) >= -1e-12 and max(numbers) <= 1 + 1e-12, 'impossible fraction')


def supported(item):
    return not item['constant'] and item['ci95'] is not None and item['ci95'][0] > 0.5


def expected(spec):
    for scope in ('stereo', 'all'):
        for i, pair in enumerate(spec['pairs']):
            yield scope, pair, 'absolute', 0.0
            if i == 0 and scope == 'stereo':
                yield scope, pair, 'absolute', spec['sensitivity_margin']
                yield scope, pair, 'tagged_guard', 0.0


def verify_result(data, spec):
    require(data['stage'] == spec['stage'] == 'paired_stereo_diagnostic' and
            data['protocol'] == round22.PROOF and data['parent_hashes'] == spec['parent_hashes'], 'source')
    require(data['new_variants'] == 0 and data['decision'] == spec['decision'] ==
            dict(status='diagnostic_only', eligible=[], proposed=None), 'candidate selection')
    require(data['passed'] is True and data['seed'] == 42 and data['draws'] == 10000, 'technical hold')
    require(data['anchors_checked'] == 39 and 0 <= data['max_drift'] <= spec['anchor_tolerance'], 'anchor drift')
    require(set(data['weights']) == {'stereo', 'all'} and
            all(re.fullmatch('[0-9a-f]{64}', v) for v in data['weights'].values()), 'resampling receipt')
    require(len(data['cases']) == 8, 'case count')
    for row, key in zip(data['cases'], expected(spec), strict=True):
        require(tuple(row[k] for k in ('scope', 'arms', 'definition', 'margin')) == key, 'contrast order')
        scope, arms, definition, margin = key
        n, m = spec['domains'][scope]
        require([row['sources'], row['clips']] == [n, m], 'wrong domain')
        cells = row['counts']
        require(len(cells) == 3 and all(len(v) == 3 for v in cells), 'sign table')
        counts = [x for v in cells for x in v]
        require(all(type(k) is int and k >= 0 for k in counts) and sum(counts) == m, 'lost clips')
        hits = cells[0][2]
        require(0 <= row['recordings_all_events'] <= row['recordings_with_event'] <= min(n, hits),
                'recording coverage')
        require(abs(row['clip_fraction']['estimate'] * m - hits) < 1e-10, 'wrong sign cell')
        for name in ('clip_fraction', 'recording_fraction', 'width_change', 'covariance_change'):
            verify_interval(row[name], n, name.endswith('_fraction'))
        anchor = spec['anchors'][scope]
        for name, metric in [('width_change', 'absolute'), ('covariance_change', 'covariance')]:
            tag = '_minus_'.join(arms) + '_' + metric
            if definition == 'tagged_guard' and metric == 'absolute':
                tag = 'side_at_power'
            require(all(abs(row[name][k] - v) <= spec['anchor_tolerance'] for k, v in anchor[tag].items()),
                    'archived contrast mismatch')
    focal, sensitivity, guarded = data['cases'][:3]
    require(sensitivity['counts'][0][2] <= focal['counts'][0][2], 'margin enlarged event')
    require(sensitivity['width_change'] == focal['width_change'] and
            sensitivity['covariance_change'] == focal['covariance_change'] == guarded['covariance_change'],
            'unexpected change to continuous outcomes')
    decision = all(supported(focal[k]) for k in ('clip_fraction', 'recording_fraction'))
    require(decision is data['paired_majority_supported'], 'incorrect majority claim')
    return True


if __name__ == '__main__':
    result = read(round22.OUT / 'result.json')
    proof = read(round22.OUT / 'proof.json')
    require(proof['weights'] == result['weights']['stereo'], 'weights')
    preserve(round22, verify_result)
    print('Verified R22', digest(round22.RUN / 'result.json'))
