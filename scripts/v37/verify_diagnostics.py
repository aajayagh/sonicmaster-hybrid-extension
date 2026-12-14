"""Check source membership, scope and internal consistency of the two T5 receipts."""
from collections import Counter
import csv
import math

from .roster import require
from .verify_panel import load, sha


def ordered_rows(path,ids):
    with path.open(encoding='utf-8-sig',newline='') as stream:
        rows=list(csv.DictReader(stream))
    require(Counter(r['sample_id'] for r in rows)==Counter(ids),'Wrong diagnostic roster')
    require(all(row['sample_id'].rsplit('_',1)[0]==row['source_id'] for row in rows),'Different source grouping')
    return rows


def check_interval(record):
    require(math.isfinite(record['estimate']),'Invalid diagnostic estimate')
    ci=record['ci95']
    if ci is not None:
        require(len(ci)==2 and math.isfinite(ci[0]) and math.isfinite(ci[1]) and ci[0]<=ci[1],'Invalid interval')


def verify_oracle(root,paths,ids):
    require(set(paths)=={'result.json','region.csv'},'O3 requires both detail and summary')
    sources=sorted({sid.rsplit('_',1)[0] for sid in ids})[:16]
    expected=[sid for sid in ids if sid.rsplit('_',1)[0] in sources]
    rows=ordered_rows(paths['region.csv'],expected)
    require(len(rows)==112,'Expected 112 diagnostic clips')
    for r in rows:
        require(all(math.isfinite(float(r[k])) for k in ('ola','o2','o3','trial','stft_inconsistency')),'Invalid O3 record')
        require(0<=float(r['ola'])<=2e-6 and 0<=int(r['regions'])<=120,'Invalid O3 telemetry')
        require(float(r['o3'])==min(float(r['o2']),float(r['trial'])),'O3 acceptance changed')
        require(r['accepted']==str(float(r['trial'])<float(r['o2'])),'O3 tie rule changed')
    d=load(paths['result.json'])
    panel=d['panel']
    require((panel['sources'],panel['clips'],panel['draws'],panel['seed'])==(16,112,10000,42),'O3 pairing changed')
    require(d['deployable'] is False and d['changed_clips']==sum(r['accepted']=='True' for r in rows),'Invalid O3 decision')
    require(d['build']['files']['diagnostics.json']==sha(root/'protocol_diagnostics.json'),'O3 protocol drift')
    effect=d['relative_improvement']
    check_interval(effect)
    contrast=panel['paired_contrasts']['O3_minus_O2']
    for key in ('pq','ssim','mrstft','fad_clap'):
        check_interval(contrast[key])
    eligible=bool(effect['estimate']>=.05 and effect['ci95'] and effect['ci95'][0]>0
                  and contrast['pq']['estimate']>=-.01 and contrast['fad_clap']['estimate']<=.005)
    require(d['screen']==eligible,'O3 screen disagrees with the prespecified margins')


def verify_codec(root,paths,ids):
    policy=load(root/'protocol_diagnostics.json')['codec']
    smoke=load(paths['codec_parity.json'])
    require(smoke['build']['files']['diagnostics.json']==sha(root/'protocol_diagnostics.json'),'Codec protocol drift')
    require(policy==smoke['policy'] and list(smoke['cases'])==policy['ids'],'Wrong codec smoke set')
    for sid,row in smoke['cases'].items():
        require(row['sample_id']==sid and row['n']==1320960,'Codec timing mismatch')
        require(row['exact']==(row['pcm_delta']==0) and math.isfinite(row['identity_max_abs']),'Malformed codec parity')
    passed=all(v['exact'] and v['identity_max_abs']<=policy['identity_tol'] for v in smoke['cases'].values())
    require(smoke['passed']==passed,'Invalid smoke verdict')
    if not passed:
        require(set(paths)=={'codec_parity.json'},'Unexpected result after failed smoke')
        return
    if 'failed_parity.json' in paths:
        failed=load(paths['failed_parity.json'])
        require(failed['sample_id'] in ids and (not failed['exact'] or
                failed['identity_max_abs']>policy['identity_tol']),'Missing failed case')
        require(set(paths)=={'codec_parity.json','failed_parity.json'},'Unexpected result after parity failure')
        return
    require(set(paths)=={'codec_parity.json','codec.csv','result.json'},'Incomplete codec result')
    rows=ordered_rows(paths['codec.csv'],ids)
    for row in rows:
        require(row['exact']=='True' and float(row['identity_max_abs'])<=policy['identity_tol'],'Codec drift on full Val')
        require(all(math.isfinite(float(row[k])) for k in ('X_mrstft','S_mrstft','T_mrstft')),'Invalid codec loss')
    groups=load(paths['result.json'])['groups']
    for name,subset in [('all',rows),('a0_win',[r for r in rows if float(r['S_mrstft'])<float(r['X_mrstft'])])]:
        group=groups[name]
        require((len(subset),len({r['source_id'] for r in subset}))==(group['clips'],group['sources']),'Wrong codec group')
        check_interval(dict(estimate=group['reduction'],ci95=group['ci95']))


def verify(root,core,files):
    paths={p.name:p for p in files}
    require(len(files)==len(paths),'Duplicate output names')
    ids=load(root/'c3b/pq.json')['ids']
    {'oracle0':verify_oracle,'codec0':verify_codec}[core](root,paths,ids)


def verify_m2(root,record):
    pins=load(root/'protocol_M2_tail.json')
    require(record['diagnostic_only'] and record['protocol']==sha(root/'protocol_M2_tail.json'),'M2 protocol drift')
    require(pins['m2_receipt']==sha(root/'export3/receipt.json') and pins['render']==sha(root/'parity0.json'),
            'Original M2 receipt or render changed')
    rows=record['cases']
    require([r['sample_id'] for r in rows]==load(root/'c3b/pq.json')['ids'],'Changed M2 roster')
    require(all(r['source_id']==r['sample_id'].rsplit('_',1)[0] for r in rows),'Changed M2 grouping')
    changed=load(root/'export3/receipt.json')['switched']
    require([r['sample_id'] for r in rows if r['switched']]==changed,'Changed M2 decisions')
    for row in rows:
        require(all(math.isfinite(row[k]) and row[k]>=0 for k in ('M0','A0','M2')),'Invalid loss')
        require(row['M2']==row['A0' if row['switched'] else 'M0'],'Different M2 arm')
    s=record['summary']
    require((s['sources'],s['clips'],s['draws'],s['seed'],s['tail_clips'])==(80,560,10000,42,56),'M2 resampling drift')
    require(s['switched']==len(changed) and s['wins']+s['losses']+s['ties']==560,'Wrong M2 counts')
    for metric in ('p95','cvar90','mrstft'):
        for m in s[metric].values():
            check_interval(m)
    for k in ('relative_improvement','switch_fraction','m2_minus_m0','gain_retained','harm_removed'):
        if s[k]['estimate'] is not None:
            check_interval(s[k])


def verify_m1(root,record):
    pins=load(root/'protocol_M1_tail.json')
    prior=load(root/'m2tail0/m2_tail.json')
    require(record['diagnostic_only'] and record['protocol']==sha(root/'protocol_M1_tail.json'),'M1 protocol drift')
    require(record['inputs']['manifest']==sha(root/'mix0/m1_manifest.json'),'Different M1 render')
    require(record['inputs']['baseline']==sha(root/'m2tail0/m2_tail.json'),'Different M0 losses')
    require(record['torch_version']==prior['torch_version'],'M1 software version drift')
    s=record['summary']
    require((s['sources'],s['clips'],s['draws'],s['seed'],s['tail_clips'])==(80,560,10000,42,56),'M1 resampling drift')
    require(list(s['arms'])==pins['arms'],'Wrong M1 variants')
    checks=load(root/'mix0/m1_manifest.json')['checks']
    require(set(s['endpoint_max_abs'])=={'ola','r0_vs_F111','r1_vs_F000','r1_vs_S','r1_vs_A0'},'Missing M1 endpoint')
    for key,rec in s['endpoint_max_abs'].items():
        require(rec['maximum']==checks[rec['largest_id']][key],'Endpoint receipt disagrees')
        require(0<=rec['median']<=rec['p95']<=rec['maximum'],'Invalid endpoint order')
    for row,original in zip(record['cases'],prior['cases'],strict=True):
        require(all(row[k]==original[k] for k in ('source_id','sample_id','M0','A0')),'Different M0 case')
        require(all(math.isfinite(row[k]) and row[k]>=0 for k in pins['arms']),'Invalid M1 loss')
    for results in s['arms'].values():
        for name in ('mrstft','delta','relative_improvement','p95','cvar90','p95_minus_m0','cvar90_minus_m0',
                     'gain_retained','harm_removed'):
            if results[name]['estimate'] is not None:
                check_interval(results[name])
