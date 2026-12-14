"""Copy verified paired results to review tables. No inference, scoring or selection."""
import math
import sys

from .build_val import R
from .confirm_contract import ARM_NAMES, validate_result
from .remote import check
from .roster import registered, require
from .select import checked_failures
from .val_tables import METRICS, bounds, save_csv
from .verify_c5 import verify_c5
from .verify_followup import verify_blind, verify_replicas
from .verify_long_report import verify_pair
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


def stability(data, proof):
    """Copy the three matched runs and Kaggle's sample SD. CI by source stays in contrasts."""
    seeds = data['systems']
    require(seeds == ['20261201', '20261202', '20261203'] and data['deployment_seed'] == 20261201,
            'Changed seed order or original run')
    rows = []
    for name, group in data['groups'].items():
        fields = [*METRICS, 'reverb_msd'] if name == 'reverb' else list(METRICS)
        stats = data['by_group'][name]
        require(set(stats) == set(fields), 'Incomplete seed summary')
        for metric in fields:
            samples = {f'seed_{s}': group['systems'][s][metric] for s in seeds}
            mean, sd = stats[metric]['mean'], stats[metric]['sd']
            require(all(math.isfinite(v) for v in (*samples.values(), mean, sd)) and sd >= 0,
                    'Invalid seed measurement')
            require(min(samples.values()) - 1e-12 <= mean <= max(samples.values()) + 1e-12,
                    'Mean outside the range of the three seeds')
            rows.append({'group': name, 'sources': group['sources'], 'clips': group['clips'], 'metric': metric,
                         'A0': group['systems']['A0'][metric], **samples, 'mean_three_seeds': mean,
                         'sample_sd_three_seeds': sd, 'report_sha256': proof})
    return rows


def diagnostics(data, study, proof):
    """Long results use recordings as units. The C5 groups each have one clip per recording."""
    if study == 'c5':
        systems, effects, _ = extract({'groups': data['groups'], 'guards': {}}, study, proof)
        distributions = []
        for name, group in data['groups'].items():
            for metric, row in group['diagnostics'].items():
                stat = row['mean']
                p10, p50, p90 = row['p10_p50_p90']
                distributions.append({'group': name, 'sources': group['sources'], 'clips': group['clips'],
                                      'metric': metric, 'mean': stat['estimate'], **bounds(stat),
                                      'valid_draws': stat['valid_draws'], 'p10': p10, 'p50': p50, 'p90': p90,
                                      'report_sha256': proof})
        return {'systems': systems, 'contrasts': effects, 'diagnostics': distributions}
    require(study == 'long', 'Unknown diagnostic study')
    recordings = []
    for r in data['rows']:
        record = {k: r[k] for k in ('id', 'frames', 'duration', 'seconds', 'rtf', 'a0_seconds',
                                    'pcm16_io_seconds', 'v5_compute_seconds', 'pcm24_io_seconds',
                                    'v5_including_io', 'v5_rtf', 'resident_bytes', 'vram_bytes', 'u_eff')}
        for name, lag in r['lag'].items():
            record[name + '_lag_samples'] = lag['samples']
            record[name + '_at_limit'] = lag['at_limit']
        recordings.append({**record, 'result_sha256': data['paired']['result']})
    comparisons = []
    for key, results in data['paired']['seams'].items():
        grid, metric, summary = key.split('/')
        for signal, result in results.items():
            entry = {'grid': grid, 'metric': metric, 'quantile': summary, 'signal': signal,
                     'sources': data['paired']['sources'], 'report_sha256': proof}
            if result is None:
                entry.update(estimate=None, low95=None, high95=None, method='not estimable', valid_draws=None)
            else:
                entry.update(estimate=result['estimate'], **bounds(result), valid_draws=result['valid_draws'])
            comparisons.append(entry)
    return {'timing': recordings, 'seams': comparisons}


def main(study):
    check()
    if study in ('c5', 'long'):
        source, paired = (R/study/k for k in ('result.json', 'paired.json'))
        if study == 'c5':
            verify_c5(R, [source, paired])
            report = load(paired)
        else:
            verify_pair(R, [source, paired])
            report = {'rows': load(source)['rows'], 'paired': load(paired)}
        for suffix, rows in diagnostics(report, study, sha(paired)).items():
            save_csv(study + '_' + suffix + '.csv', rows)
        return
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
    proof = sha(path)
    tables = dict(zip(('systems', 'contrasts', 'guards'), extract(data, study, proof), strict=True))
    if study == 'seeds':
        tables['stability'] = stability(data, proof)
    for suffix, rows in tables.items():
        save_csv(study + '_' + suffix + '.csv', rows)


if __name__ == '__main__':
    main(sys.argv[1])
