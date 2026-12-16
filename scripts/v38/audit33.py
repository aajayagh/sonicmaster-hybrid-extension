"""Audit already-computed R33 evidence without running a numerical worker on the host."""
from collections import Counter
from math import isfinite

from . import repair33 as run
from .audit import require
from .common import read
from .screen_offline import preserve

B = 10000
N = 80
TOL = 1e-9
POS = 'positive'
NON = 'nonpositive'
NA = 'missing'
ORIGINAL = ('e100k5', 'sum23')


def finite(x):
    return type(x) in (float,int) and isfinite(x)


def count(x):
    return type(x) is int and 0 <= x <= B


def near(a,b):
    return finite(a) and finite(b) and abs(a-b) <= TOL


def limits(x):
    return isinstance(x,list) and len(x) == 2 and all(map(finite,x)) and x[0] <= x[1]


def summary(row, optional=False, with_bca=False, probability=False):
    n = row['support']
    require(count(n) and count(row['nonpositive']) and row['nonpositive'] <= n, 'support')
    require(finite(row['point']) and len(row['omit']) == N, 'point and omissions')
    require(all(finite(v) or (optional and v is None) for v in row['omit']), 'omission value')
    require(optional or n == B,'incomplete panel')
    require(limits(row['percentile95']) if n else row['percentile95'] is None,'empirical interval')
    require(('bca95' in row) == with_bca,'BCa scope')
    if with_bca:
        require(row['bca95'] is None or limits(row['bca95']),'BCa interval')
    if probability:
        require(all(0 <= v <= 1 for v in [row['point'], *row['omit'], *(row['percentile95'] or [])]
                    if v is not None),'mixing probability')


def cells(info, cases):
    totals, negative = Counter(), Counter()
    missed = 0
    for label, n in info['signs'].items():
        row = label.split('/')
        require(len(row) == 4 and count(n) and n > 0,'sign cell')
        for k, v in zip('DFEM',row):
            require(v in (POS,NON) or (k == 'E' and v == NA),'sign status')
            totals[k,v] += n
        _, f, e, m = row
        if e == NA:
            missed += n
        if m == NON:
            key = ('fixed_nonpositive' if f == NON else 'unsupported' if e == NA else
                   'retuned' if e == NON else 'reoptimized')
            negative[key] += n
    require(sum(info['signs'].values()) == B,'joint count')
    for k in 'DFEM':
        require(totals[k,NON] == cases[k]['nonpositive'] and B-totals[k,NA] == cases[k]['support'],
                'inconsistent marginal')
    keys = {'fixed_nonpositive','unsupported','retuned','reoptimized'}
    require(set(info['reasons']) == keys and all(count(info['reasons'][k]) and
            info['reasons'][k] == negative[k] for k in keys), 'nonpositive partition')
    losses = sum(negative.values())
    require(count(info['losses']) and 0 < losses == info['losses'] and count(info['support_lost']) and
            info['support_lost'] == missed,'losses')
    flips = losses-negative['fixed_nonpositive']
    require(count(info['reversals']) and flips == info['reversals'] and
            info['majority'] is (2*flips > losses),'majority')


def pairs(info, controls):
    ranks = {name:i for i,name in enumerate(controls)}
    def valid(v):
        return len(v)==2 and v[0] in ranks and v[1] in ranks and ranks[v[0]] < ranks[v[1]]
    pairs_seen = {}
    for row in info['optimizer']:
        pair = (row['left'],row['right'])
        require(valid(pair) and pair not in pairs_seen, 'optimizer pair')
        require(count(row['draws']) and count(row['nonpositive']) and
                0 < row['draws'] and row['nonpositive'] <= row['draws'], 'optimizer population')
        pairs_seen[pair] = row['draws']
    require(sum(pairs_seen.values()) == B and sum(v['nonpositive'] for v in info['optimizer']) ==
            info['losses'],'optimizer margins')
    require(count(info['switched']) and info['switched'] == B-pairs_seen.get(ORIGINAL,0),
            'optimizer changes')
    require(count(info['strict_gain']) and info['strict_gain'] + info['support_lost'] <= info['switched']
            and info['reasons']['reoptimized'] + info['support_lost'] <= info['switched'],'switch support')
    require(len(info['omission_pairs']) == N and all(map(valid,info['omission_pairs'])),'omission pairs')


def check_omissions(cases, diagnostic, info):
    increments = info['increments']
    require(set(increments) == {'F-D','E-F','M-E','M-F'}, 'increment identities')
    for key, row in increments.items():
        summary(row, optional='E' in key)
        expected = cases['E']['support'] if 'E' in key else B
        require(row['support'] == expected,'increment support')
    require(diagnostic['E_right']['support'] == cases['E']['support'],'endpoint availability')
    for i in range(-1,N):
        def at(item):
            return item['point'] if i == -1 else item['omit'][i]
        e, m = at(cases['E']), at(cases['M'])
        require((e is None) == (at(diagnostic['E_right']) is None), 'missing bracket')
        require(e is None or m <= e+TOL,'optimized upper boundary')
        if i >= 0 and tuple(info['omission_pairs'][i]) == ORIGINAL:
            require(near(e,m),'unchanged pair')
        for label,item in increments.items():
            a, b = [at(cases[k]) for k in label.split('-')]
            if a is None or b is None:
                require(at(item) is None,'imputed contrast')
            else:
                require(near(at(item),a-b),'inconsistent contrast')


def verify_result(data,spec):
    for key in ('stage','parent','weights','decision'):
        require(data[key] == spec[key],key)
    require(data['protocol'] == run.PROOF and data['stage'] == 'matched_gap_decomposition' and
            data['decision'] == dict(status='diagnostic_only',eligible=[],proposed=None),'scope')
    require(data['passed'] is True and data['constructed'] == spec['technical']['constructed'] == 5 and
            (data['sources'],data['clips'],data['seed'],data['draws'],data['new_variants']) ==
            (N,560,42,B,0),'technical admission')
    require(spec['technical']['tolerance'] == TOL and spec['technical']['independent_hulls'] == B+N+1,
            'tolerance')
    require(set(data['errors']) == {'pq','ssim','direct','matched','hull'}, 'technical fields')
    for key, value in data['errors'].items():
        limit = spec['tolerances'][key] if key in ('pq','ssim') else TOL
        require(finite(value) and 0 <= value <= limit,'technical error')
    cases, extra = data['cases'], data['diagnostic']
    require(set(cases) == set('DFEM') and set(extra) == {'D_pq','F_pq','E_right','M_right'},'estimands')
    for k,row in cases.items():
        summary(row,optional=k=='E',with_bca=k!='E')
    for k,row in extra.items():
        summary(row,optional=k=='E_right',probability=k.endswith('_right'))
    info = data['decomposition']
    require(finite(info['max_residual']) and 0 <= info['max_residual'] <= TOL,'telescoping residual')
    cells(info,cases)
    pairs(info,spec['control_names'])
    check_omissions(cases,extra,info)
    prior = read(run.RUN.parent/'r23/result.json')
    direct = prior['paired_contrasts']['shape23_minus_sum23']['ssim']
    matched = prior['matched']['shape23']['simple']
    require(matched['mixture'] == spec['fixed'] and near(extra['F_pq']['point'],0.),'frozen anchor')
    require(all(near(extra[k]['point'],spec['fixed']['prob_right']) for k in ('E_right','M_right')),
            'anchor probabilities')
    require(near(cases['D']['point'],direct['estimate']) and limits(cases['D']['bca95']) and
            all(near(a,b) for a,b in zip(cases['D']['bca95'],direct['ci95'],strict=True)), 'direct replication')
    require(all(near(cases[k]['point'],matched['estimate']) for k in 'FEM') and
            all(near(a,b) for a,b in zip(cases['M']['percentile95'],matched['conditional_ci95'],strict=True)),
            'matched replication')
    require(all(near(a,b) for a,b in zip(cases['M']['omit'],matched['leave_source_out'].values(),strict=True)),
            'R23 omission order')


if __name__ == '__main__':
    preserve(run,verify_result)
