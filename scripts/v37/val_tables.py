"""Export the Kaggle estimates verbatim into narrow, reviewable Val tables. No rescoring."""
import csv
import io
import math

from scripts.extension.v5_c3_validation import CANDIDATES, OVERRIDE
from .build_val import R
from .remote import check
from .roster import require
from .select import checked_failures, verify_decisions
from .verify_panel import load, sha

GROUPS = {'all': 560, 'single': 320, 'double': 160, 'triple': 80, 'reverb': 214, 'non_reverb': 346}
METRICS = ('pq', 'ssim', 'kl1000', 'fad_clap')
ARMS = ('base_ctf', *CANDIDATES)
ENV = (OVERRIDE, 'k05', 'k1', 'M2', 'r0.25', 'r0.5', 'r0.75', 'r1')


def bounds(d):
    low, high = d['ci95'] if d['ci95'] is not None else (None, None)
    require(low is None or (math.isfinite(low) and math.isfinite(high) and low <= high), 'Invalid CI')
    return dict(low95=low, high95=high, method=d['method'])


def extract(data, panel, reference):
    names = (*ARMS, *(arm+'_16' for arm in ARMS)) if panel == 'A1' else ENV
    require(data['protocol'] == sha(R/'protocol_A1.json'), 'A1 protocol changed')
    require(set(data['guards']) == set(names), 'Unexpected arms')
    require(set(data['groups']) == set(GROUPS), 'Incomplete groups')
    require(data['stage'] == (0 if panel == 'A1' else 1), 'Different report stage')
    measures, paired, guards = [], [], []
    for group, count in GROUPS.items():
        d = data['groups'][group]
        require((d['draws'], d['seed'], d['clips']) == (10000, 42, count), 'Wrong paired design')
        require(d['sources'] == (79 if group == 'reverb' else 80) if group in ('all','reverb') else
                0 < d['sources'] <= 80, 'Unexpected source count')
        require(set(d['systems']) == {'A0', *names}, 'Incomplete score set')
        keys = (*METRICS, 'reverb_msd') if group == 'reverb' else METRICS
        base = dict(panel=panel, group=group, sources=d['sources'], clips=d['clips'])
        for arm, values in d['systems'].items():
            require(set(values) == set(keys) and all(map(math.isfinite,values.values())), 'Incomplete measurement')
            measures.append(dict(**base, arm=arm, **{k:values.get(k) for k in (*METRICS,'reverb_msd')}))
        for arm in names:
            require(arm+'_minus_A0' in d['paired_contrasts'], 'Missing paired comparison')
        for contrast, values in d['paired_contrasts'].items():
            require(set(values)==set(keys), 'Missing paired metric')
            for key in keys:
                m=values[key]
                require(math.isfinite(m['estimate']), 'Missing paired effect')
                paired.append(dict(**base, contrast=contrast,metric=key,estimate=m['estimate'],
                                   **bounds(m),valid_draws=m['valid_draws'],jackknife_center=m.get('jackknife_estimate')))
    for arm in names:
        checked_failures(data,arm,set(reference))
        for tag, expected in reference.items():
            g=data['guards'][arm]['attributes'][tag]
            require(g['n']==expected['n'] and g['eligible']==expected['eligible'],'Guard coverage changed')
            require(len(g['leave_source_out'])==g['sources'], 'Incomplete leave-one-source-out results')
            guards.append(dict(panel=panel,arm=arm,attribute=tag,clips=g['n'],sources=g['sources'],
                               eligible=g['eligible'],guard=g['guard'],violated=g['violated'],**bounds(g),
                               median_delta_over_median_input=g['median_delta_over_median_input'],
                               max_shift=g['max_shift'],flips=g['flips'],undefined_bootstraps=g['undefined'],
                               undefined_deletions=g['loo_undefined']))
    return measures,paired,guards


def save_csv(name, records):
    temp=io.StringIO()
    writer=csv.DictWriter(temp, fieldnames=list(records[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(records)
    payload=temp.getvalue().encode('utf-8')
    dest=R/name
    check()
    if dest.exists():
        require(dest.read_bytes()==payload,'Conflicting evidence '+name)
    else:
        with dest.open('xb') as stream:
            stream.write(payload)
    print(name,len(records),sha(dest))


def main():
    check()
    a1=load(R/'c3b_A1_selection.json')
    env=load(R/'env_result.json')
    choice=verify_decisions(a1,env)
    ref=load(R/'c3b/summary.json')['guards'][OVERRIDE]['attributes']
    a=extract(a1,'A1',ref)
    b=extract(env,'EnvA0',ref)
    for name,x,y in zip(('val_systems.csv','val_contrasts.csv','val_guards.csv'),a,b,strict=True):
        save_csv(name,x+y)
    print('A1',choice,'EnvA0',env['decision'])


if __name__=='__main__':
    main()
