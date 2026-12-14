"""Copy verified paired results to review tables. No inference, scoring or selection."""
import math
import sys

from .build_val import R
from .confirm_contract import ARM_NAMES, validate_result
from .remote import check
from .roster import registered, require
from .select import checked_failures
from .val_tables import METRICS, bounds, save_csv
from .verify_followup import verify_blind, verify_replicas
from .verify_panel import OVERRIDE, load, sha

REPORTS = {'independent': 'independent/result.json', 'blind': 'blind_result.json', 'seeds': 'seedeval3/result.json'}


def independent_roster(rows, data, tags):
    """Check every denominator against the preregistered manifest, including absent tags."""
    subsets = {
        'all': lambda t: True,
        'single': lambda t: len(t) == 1,
        'double': lambda t: len(t) == 2,
        'triple': lambda t: len(t) == 3,
        'reverb': lambda t: bool(t & {'small', 'big', 'mix', 'real'}),
    }
    tagged = [(row['source_id'], set(row['degradations'])) for row in rows]
    reverb = subsets['reverb']
    subsets['non_reverb'] = lambda t: not reverb(t)
    require(set(data['groups']) == set(subsets), 'Unexpected independent groups')
    for name, keep in subsets.items():
        group = data['groups'][name]
        ids = [src for src, label in tagged if keep(label)]
        require((group['sources'], group['clips']) == (len(set(ids)), len(ids)), 'Group membership changed')
        require(set(group['systems']) == set(ARM_NAMES), 'Missing measurement column')
        require(set(group['paired_contrasts']) == {'candidate_minus_A0', 'candidate_minus_base_ctf',
                                                  'base_ctf_minus_A0'}, 'Changed comparisons')
    require(set(data['guards']) == {'candidate', 'base_ctf'}, 'Unexpected guard scope')
    for system in data['guards']:
        checked_failures(data, system, tags)
        for tag, guard in data['guards'][system]['attributes'].items():
            ids = [src for src, label in tagged if tag in label]
            require((guard['sources'], guard['n']) == (len(set(ids)), len(ids)), 'Guard membership changed')
            require(set(guard.get('leave_source_out', {})) == set(ids), 'Incomplete guard sensitivity')


def extract(data, study, proof):
    scores, effects, guards = [], [], []
    for label, group in data['groups'].items():
        base = {'study': study, 'group': label, 'sources': group['sources'], 'clips': group['clips']}
        fields = [*METRICS, 'reverb_msd'] if label == 'reverb' else list(METRICS)
        require((group['draws'], group['seed']) == (10000, 42), 'Wrong bootstrap design')
        for arm, row in group['systems'].items():
            require(set(row) == set(fields) and all(map(math.isfinite, row.values())), 'Missing system metric')
            scores.append({**base, 'arm': arm, **{k: row.get(k) for k in (*METRICS, 'reverb_msd')},
                           'report_sha256': proof})
        for name, metrics in group['paired_contrasts'].items():
            require(set(metrics) == set(fields), 'Missing paired metric')
            for key in fields:
                value = metrics[key]
                require(math.isfinite(value['estimate']) and 0 < value['valid_draws'] <= group['draws'],
                        'Invalid paired measurement')
                effects.append({**base, 'contrast': name, 'metric': key, 'estimate': value['estimate'],
                                **bounds(value), 'valid_draws': value['valid_draws'],
                                'jackknife_center': value.get('jackknife_estimate'), 'report_sha256': proof})
    for arm, table in data['guards'].items():
        for tag, row in table['attributes'].items():
            eligible = row['n'] >= 10
            require(row['eligible'] == eligible, 'Guard eligibility changed')
            if not row['n']:
                require(row.get('guard') is None and row.get('violated') is None, 'Empty guard has a verdict')
            elif eligible:
                require(row['violated'] == (row['guard'] > .05), 'Wrong guard decision')
            limits = bounds(row) if row['n'] else {'low95': None, 'high95': None, 'method': 'no observations'}
            teacher = 'A0_blind' if study == 'blind' and arm.endswith('_blind') else 'A0'
            guards.append({'study': study, 'arm': arm, 'teacher': teacher, 'attribute': tag, 'clips': row['n'],
                           'sources': row['sources'], 'eligible': eligible, 'guard': row.get('guard'),
                           'violated': row.get('violated') if eligible else None, **limits,
                           'median_delta_over_median_input': row.get('median_delta_over_median_input'),
                           'max_shift': row.get('max_shift'), 'flips': row.get('flips'),
                           'undefined_bootstraps': row.get('undefined'), 'undefined_deletions': row.get('loo_undefined'),
                           'report_sha256': proof})
    return scores, effects, guards


def main(study):
    check()
    path = R/REPORTS[study]
    data = load(path)
    if study == 'independent':
        validate_result(R, 'reduce', data)
        tags = set(load(R/'c3b_A1_selection.json')['guards'][OVERRIDE]['attributes'])
        independent_roster(registered(study, R/'external', None), data, tags)
    elif study == 'blind':
        verify_blind(R, data)
    else:
        verify_replicas(R, data)
    for suffix, rows in zip(('systems', 'contrasts', 'guards'), extract(data, study, sha(path)), strict=True):
        save_csv(study + '_' + suffix + '.csv', rows)


if __name__ == '__main__':
    main(sys.argv[1])
