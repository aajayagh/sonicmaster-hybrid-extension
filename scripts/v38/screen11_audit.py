"""Review the exact-rank check separately from the original R22 results."""
import math
from . import screen11_dispatch as job
from .common import read
from .audit import require
from .screen_offline import preserve


def check_record(v, original, n, tol):
    require(v['valid_draws'] == 10000 and v['omissions'] == n, 'incomplete rank check')
    for prefix in ('', 'early_'):
        a, b = v[prefix + 'less'], v[prefix + 'ties']
        require(type(a) is int and type(b) is int and min(a, b) >= 0 and a + b <= 10000, 'ranks')
    require(math.isfinite(v['point']) and abs(v['point'] - original['estimate']) <= tol and
            0 <= v['max_drift'] <= tol and v['published'] == original['ci95'], 'frozen frequency')
    for field in ('ci95', 'early_ci95', 'published'):
        lo, hi = v[field]
        require(0 <= lo <= hi <= 1, 'interval')
    replay = all(abs(a-b) <= tol for a, b in zip(v['early_ci95'], v['published'], strict=True))
    change = max(abs(a-b) for a, b in zip(v['ci95'], v['published'], strict=True))
    require(v['replay'] is replay and change == v['span_change'], 'interval comparison')


def verify_result(data, spec):
    require(data['stage'] == spec['stage'] and data['protocol'] == job.PROOF and
            data['parent'] == spec['parent'] and data['passed'] is True, 'rank binding')
    require(data['proposed'] is None and not data['performance_scored'], 'technical scope')
    original = read(job.RUN.parent / 'r22/result.json')
    require(len(data['cases']) == len(original['cases']) == 8, 'case count')
    for row, old in zip(data['cases'], original['cases'], strict=True):
        require(all(row[k] == old[k] for k in ('scope', 'arms', 'clips', 'sources', 'margin'))
                and row['field'] == old['definition'], 'case identity')
        require(1 <= row['multiple'] <= 420 and 420 % row['multiple'] == 0, 'integer multiple')
        for mode in ('clip', 'recording'):
            check_record(row[mode], old[mode + '_fraction'], old['sources'], spec['tolerance'])
        if row['scope'] == 'all':
            require(row['multiple'] == 7 and all(row['clip'][k] == row['recording'][k]
                    for k in ('point', 'ci95', 'less', 'ties')), 'exact weighting identity')
    require(data['all_early_reproduced'] is all(row[k]['replay'] for row in data['cases']
            for k in ('clip', 'recording')), 'early replay')
    for i, key in enumerate(('primary', 'margin_sensitivity')):
        require(data[key] is all(not v['constant'] and v['ci95'][0] > 0.5
                for v in (data['cases'][i][k] for k in ('clip', 'recording'))), 'direction')
    return True


if __name__ == '__main__':
    preserve(job, verify_result)
