"""Private CPU QA for report functions with tiny synthetic arrays. No model, audio or study data."""
from pathlib import Path

import numpy as np
from threadpoolctl import threadpool_limits

from .c5_report import summarize
from .long import boundary
from .m3 import compare, select
from .worker import M0, OUT, read, save, sha


def main():
    tests = []
    rng = np.random.default_rng(42)
    size = 12

    def sample():
        return {**{m: rng.random(size) for m in ('pq', 'ssim', 'kl1000', 'msd')},
                'emb': rng.normal(size=(size, 4)), 'errors': list(range(size))}

    spec = read(Path('protocol_M3_report.json'))
    # Use a small fixture with two clips per source, one of each tagged for reporting.
    spec['groups'] = {k: {'clips': n, 'sources': 6, 'draws': 10000, 'seed': 42}
                      for k, n in [('all', 12), ('reverb', 6)]}
    rows = [{'source_id': str(i // 2), 'degradations': ['real' if i % 2 else 'clip']} for i in range(size)]
    x, y = sample(), sample()
    clean = rng.normal(size=(6, 4)).repeat(2, axis=0)
    keep = np.arange(size) % 3 != 0
    a, b = rng.random(size) + 1, rng.random(size) + 1
    decisions = {'R0_train': ~keep, **dict.fromkeys(spec['diagnostics'], keep)}
    decisions['M2'] = np.roll(keep, 1)
    val = {k: select(x, y, flag) for k, flag in decisions.items()}
    losses = {k: np.where(flag, b, a) for k, flag in decisions.items()}
    val.update({'A0': x, M0: y})
    losses.update({'A0': a, M0: b})
    for group in ('all', 'reverb'):
        result = compare(rows, val, losses, clean, spec, group)
        contrasts = result['paired_contrasts']
        assert len(contrasts) == 7 and result['draws'] == 10000
        same = contrasts['R1_matched_minus_R0_matched']
        assert same['fad_clap']['estimate'] == same['relative_improvement']['estimate'] == 0
        assert same['relative_improvement']['valid_draws'] == 10000
        tests.append('m3_same_policy_' + group)
        idx = slice(1, None, 2) if group == 'reverb' else slice(None)
        expected = 1 - losses['R1_matched'][idx].sum() / losses['M2'][idx].sum()
        assert abs(contrasts['R1_matched_minus_M2']['relative_improvement']['estimate'] - expected) < 1e-12
        tests.append('m3_ratio_of_sums_' + group)
        assert ('reverb_msd' in same) == (group == 'reverb')
        if group == 'reverb':
            assert abs(result['systems']['R1_matched']['reverb_msd'] - val['R1_matched']['msd'][idx].mean()) < 1e-12
            tests.append('reverb_fixed_decisions')

    spec = read(Path('protocol_C5_report.json'))
    spec['groups'] = {'all': size, 'real': 4, 'clip': 4, 'bright': 4}
    rows = [{'source_id': str(i), 'degradations': [['real', 'clip', 'bright'][i % 3]]} for i in range(size)]
    diag = [dict.fromkeys(spec['diagnostics'], i / size) for i in range(size)]
    values = {arm: sample() for arm in spec['systems']}
    groups = summarize(rows, diag, values, rng.normal(size=(size, 4)), spec)
    for name, n in spec['groups'].items():
        group = groups[name]
        assert group['sources'] == group['clips'] == n and len(group['paired_contrasts']) == 3
        assert group['paired_contrasts']['candidate_minus_A0']['fad_clap']['valid_draws'] == 10000
        selection = [i for i, row in enumerate(rows) if name == 'all' or name in row['degradations']]
        assert np.isclose(group['diagnostics']['u_eff_mean']['p10_p50_p90'][1], np.median(selection) / size)
        tests.append('c5_source_groups_' + name)

    # Grid alignment and undefined phase at silent windows, with an off-grid final chunk.
    silence = np.zeros((21 * 44100, 2), dtype='float32')
    for seconds, count in [(4, 6), (20, 1)]:
        grid = boundary(silence, seconds)
        assert grid['n'] == count and grid['at_join']['phase_distance']['undefined'] == count
        assert grid['at_join']['abs_energy_db']['p95'] == 0
        tests.append(f'boundary_{seconds}s')
    files = read(Path('qa_files.json'))
    assert all(sha(Path(path)) == h for path, h in files.items())
    save(OUT/'followupqa.json', {'synthetic_only': True, 'tests': tests, 'files': files})


if __name__ == '__main__':
    with threadpool_limits(1):
        main()
