"""Cross-check reported Val summaries before archiving. No score estimation or selection."""
from math import isclose, isfinite

from .confirm_contract import validate_lock
from .roster import require
from .select import checked_failures
from .verify_diagnostics import check_interval
from .verify_panel import OVERRIDE, load, sha


def verify_groups(data, reference, original, systems, comparisons, arms):
    """The blind and repeat-seed jobs must use the same Val groups and anchors as A1."""
    groups = data['groups']
    require(groups.keys() == reference['groups'].keys(), 'Missing or extra Val subgroup')
    for label, group in groups.items():
        base = reference['groups'][label]
        require((group['sources'], group['clips'], group['draws'], group['seed']) ==
                (base['sources'], base['clips'], 10000, 42), 'Unexpected paired sample')
        fields = base['systems'][OVERRIDE].keys()
        require(set(group['systems']) == systems, 'Wrong Val systems')
        for row in group['systems'].values():
            require(row.keys() == fields and all(map(isfinite, row.values())), 'Bad system measurements')
        for key, anchor in [('A0', 'A0'), (original, OVERRIDE)]:
            require(all(isclose(group['systems'][key][k], base['systems'][anchor][k],
                                rel_tol=0, abs_tol=1e-6) for k in fields), 'A1 reference mismatch')
        require(set(group['paired_contrasts']) == comparisons, 'Missing or extra paired comparison')
        for contrast in group['paired_contrasts'].values():
            require(contrast.keys() == fields, 'Incomplete paired measurements')
            for item in contrast.values():
                check_interval(item)
                require(0 < item['valid_draws'] <= group['draws'], 'Invalid draw count')

    expected = reference['guards'][OVERRIDE]['attributes']
    require(set(data['guards']) == arms, 'Missing or unexpected guard arm')
    for arm in arms:
        checked_failures(data, arm, set(expected))
        for tag, row in data['guards'][arm]['attributes'].items():
            prior = expected[tag]
            require((row['n'], row['sources']) == (prior['n'], prior['sources']) and
                    row['leave_source_out'].keys() == prior['leave_source_out'].keys(),
                    'Changed sources for guard ' + tag)
            require(row['violated'] == (row['eligible'] and row['guard'] > .05), 'Wrong guard flag')


def verify_blind(root, data):
    lock = validate_lock(root)
    require(lock['arm'] == OVERRIDE and lock['kappa'] == 0, 'Expected frozen M0 without EnvA0')
    ref = root/'blindref0/receipt.json'
    measured = root/'arm-score4/receipt.json'
    score = load(measured)
    require(data['stage'] == 2 and data['env_protocol'] == sha(root/'protocol_envA0.json') and
            data['blind_receipts'] == [sha(ref), sha(measured)], 'Wrong blind receipts')
    require(score['arms'] == ['M0_blind'] and score['kappa'] == lock['kappa'] and
            score['baseline'] == sha(ref) and score['manifest'] == sha(root/'blind0/blind_manifest.json'),
            'Blind render or teacher changed')
    require(score['versions'] == load(ref)['versions'] == load(root/'export0/receipt.json')['versions'],
            'Mixed scoring versions')
    controls = ['A0_blind', OVERRIDE]
    comparisons = {'M0_blind_minus_' + b for b in controls}
    arms = {'M0_blind', *controls}
    verify_groups(data, load(root/'c3b_A1_selection.json'), OVERRIDE, {'A0', *arms}, comparisons, arms)
    require(set(data['warnings']) == comparisons, 'Unexpected warning scope')
    for baseline in controls:
        name = 'M0_blind_minus_' + baseline
        row = data['groups']['all']['paired_contrasts'][name]
        pq = row['pq']
        require(pq['ci95'] is not None, 'Missing PQ confidence interval')
        expected = {
            'pq': pq['estimate'] <= -.05 and pq['ci95'][1] < 0,
            'ssim': row['ssim']['estimate'] <= -.02,
            'guards': len(data['guards']['M0_blind']['violations']) >
                      len(data['guards'][baseline]['violations']),
        }
        require(data['warnings'][name] == expected, 'Blind warning mismatch for ' + baseline)


def verify_replicas(root, data):
    lock = validate_lock(root)
    policy = load(root/'protocol_seed_execution.json')
    original = str(lock['seed'])
    repeats = [str(s) for s in policy['replicates']]
    seeds = [original, *repeats]
    require(data['systems'] == seeds and data['deployment_seed'] == lock['seed'], 'Wrong seed list')
    require(data['versions'] == policy['versions'] == load(root/'export0/receipt.json')['versions'] and
            data['inputs']['baseline'] == sha(root/'export0/receipt.json'), 'A1 reference changed')
    comparisons = {s + '_minus_A0' for s in seeds} | {s + '_minus_' + original for s in repeats}
    verify_groups(data, load(root/'c3b_A1_selection.json'), original, {'A0', 'input', *seeds},
                  comparisons, set(seeds))
    require(data['by_group'].keys() == data['groups'].keys(), 'Missing seed summary')
    for label, group in data['groups'].items():
        summary = data['by_group'][label]
        require(summary.keys() == group['systems'][original].keys(), 'Missing seed measure')
        for stat in summary.values():
            require(isfinite(stat['mean']) and isfinite(stat['sd']) and stat['sd'] >= 0,
                    'Invalid seed summary')
    scores = data['groups']['all']['systems']
    require(set(data['hard_gate']) == set(seeds), 'Wrong seed gate scope')
    for seed in seeds:
        passed = (not data['guards'][seed]['violations'] and
                  scores[seed]['kl1000'] <= 1.05 * scores['A0']['kl1000'] and
                  scores[seed]['ssim'] >= scores['A0']['ssim'] + .12)
        require(data['hard_gate'][seed] is passed, 'Inconsistent hard gate for ' + seed)


def verify_m3(root, data):
    """Compare the reported routing coverage to the policy and anchors to the correct encoding."""
    protocol = root/'protocol_M3_report.json'
    spec = load(protocol)
    require(data['report_protocol'] == sha(protocol) and
            all(sha(root/k) == v for k, v in spec['inputs'].items()), 'M3 reporting inputs changed')
    policy = load(root/'m3route0/policy.json')['keep']
    require(data['kept'] == {a: sum(mask) for a, mask in policy.items()}, 'Changed M3 coverage')
    arms = set(spec['diagnostics'])
    require(set(data['diagnostics']) == set(data['guards']) == arms, 'Missing routing diagnostics')
    a1 = load(root/'c3b_A1_selection.json')
    tags = set(a1['guards'][OVERRIDE]['attributes'])
    for arm in arms:
        checked_failures(data, arm, tags)
        require(data['diagnostics'][arm]['returned_to_A0'] == policy[arm].count(False),
                'Wrong number of A0 returns')
    comparisons = {'_minus_'.join(c) for c in [spec['primary'], *spec['secondary'], *spec['additional']]}
    require(data['encoding'] in ('PCM16', 'PCM24'), 'Unexpected M3 encoding')
    original = OVERRIDE + ('_16' if data['encoding'] == 'PCM16' else '')
    for label, counts in spec['groups'].items():
        group = data if label == 'all' else data[label]
        require(all(group[k] == count for k, count in counts.items()), 'Wrong M3 cohort')
        fields = set(spec['metrics'])
        if label == 'reverb':
            fields.add(spec['reverb_extra'])
        require(set(group['systems']) == {*policy, 'A0', OVERRIDE}, 'Different M3 systems')
        for row in group['systems'].values():
            require(set(row) == fields and all(map(isfinite, row.values())), 'Incomplete M3 measurements')
        for key, anchor in [('A0', 'A0'), (OVERRIDE, original)]:
            baseline = a1['groups'][label]['systems'][anchor]
            require(all(isclose(group['systems'][key][k], v, abs_tol=1e-6, rel_tol=0)
                        for k, v in baseline.items()), 'M3 encoding or reference mismatch')
        require(set(group['paired_contrasts']) == comparisons, 'Missing M3 contrast')
        for row in group['paired_contrasts'].values():
            require(set(row) == fields | {'relative_improvement'}, 'Missing paired M3 measure')
            for metric in row.values():
                check_interval(metric)
            effect = row['relative_improvement']
            require(effect['valid_draws'] + effect['undefined_draws'] == counts['draws'],
                    'Unaccounted M3 bootstrap draws')
