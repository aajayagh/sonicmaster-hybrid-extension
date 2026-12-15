"""Receipt, gate, and selection checks only. Never load signals, embeddings, or estimate scores."""
import csv
import io
import json
import math

from .audit import hold, require, rows, validate_results
from .round13 import LOCAL as PREV, RUN as PRIOR
from .round15 import (D, GPU_LIMIT, KEYS, LIMIT, LOCAL, PROFILES, PROOF, RUN,
                      RENDERS, TRANSFER, WAVES, audit, check_views, check_wave,
                      collected, digest, job, protocol, read, receipt, recovered)

DIRECT = ['k05','broad','down','paired','neg','lr','neglr','anchor','g100k5']


def comparison_grid(spec):
    return [[f'{code}{t}k5' for code in 'tvwyjoxzg'] for t in spec['cutoffs']]+[DIRECT]


def check_package(name,target,index,files,logs):
    verified = read(LOCAL/(name+'-verified.json'))
    folder = LOCAL/'stage'/target.split('/')[1]
    manifest = folder/index
    require(verified['private'] and verified['target']==target and verified['protocol']==PROOF
            and verified['run_id']=='r15' and verified['phase']=='verified' and verified in logs,
            'private stage binding')
    require(digest(manifest)==verified['manifest'], 'package manifest')
    require(read(manifest)==dict(protocol=PROOF,files=files), 'part digests')
    require({f.name for f in folder.iterdir()}=={*files,index,'dataset-metadata.json'}, 'package members')
    require(all(digest(folder/k)==v for k,v in files.items()), 'package file changed')
    return verified


def extraction(rev):
    """Publish the generation receipt separately from subsequent waveform scoring."""
    pin=audit('views')
    proof=check_views()
    plan=job('views')
    remote=read(collected('views')/'remote.json')
    ticket=read(receipt('views'))
    ack=read(LOCAL/'submitted'/plan['slug'])
    require(remote==dict(ref=plan['ref'],version=1,sha256=pin['sha'],private=True,
                         gpu=True,internet=False),'GPU isolation')
    require(ticket['ref']==remote['ref'] and ticket['job_sha']==pin['sha'] and ticket['gpu'] and
            ticket['quota']['available_hours']>=1.25 and 0<=ticket['gpu_active']<2 and
            0<=ticket['cpu_active']<=5 and all(ack[k]==v for k,v in ticket.items()),'GPU lease')
    lines=[l for l in (D/'LEASE.md').read_text().splitlines() if plan['ref']+' · GPU' in l]
    require(len(lines)==1 and pin['sha'] in lines[0] and ticket['time'] in lines[0],'launch receipt')
    require(proof['revision']==pin['source']['revision']==rev,'GPU registration')
    card=dict(remote=remote,rejected=None,time=ticket['time'],ack=ack['acknowledged'],
              metadata=pin['meta'],source=pin['source'],proof=proof)
    return dict(run_id='r15',stage='extraction_only',protocol_commit=rev,protocol=PROOF,jobs=[card],
                gpu_seconds=proof['elapsed'],interpretation='Three inverse views per clip. No validation score.')


def export_extraction():
    record=extraction(protocol(True)[0])
    target=RUN/'extraction.json'
    hold(target,(json.dumps(record,indent=2,allow_nan=False)+'\n').encode())
    print('Verified extraction',record['gpu_seconds'],digest(target))


def receipts(rev):
    logs = [json.loads(x) for x in (D/'ACCESS.jsonl').read_text().splitlines()]
    spec=read(RUN/'protocol.json')
    views=check_views()
    model=spec['inputs']['residual']
    require(spec['compute']['jobs']==KEYS and len(KEYS)==15, 'job manifest')
    require(digest(PRIOR/'training.json')==spec['inputs']['r13_training'] and
            model==read(PRIOR/'training.json')['fit_sha256'], 'R13 model binding')
    cards=[]
    actual={k:check_wave(k) for k in RENDERS}
    require(all(item['model_sha']==model and item['views_sha']==views['payload']
                for item in actual.values()), 'different weights or views')
    from .common import stage
    binaries={'a0.bin':read(stage('inputs')/'r06-index.json')['files']['a0.bin']}
    binaries.update({k+'.bin':p['payload']['embeddings.npz'] for k,p in actual.items()})
    waves=check_package('waves',WAVES,'waves15.json',binaries,logs)
    parts={f'part{i}.bin':digest(collected(f'part{i}')/'draws.bin') for i in range(8)}
    parts.update({k+'-'+field+'.bin':p['payload'][field+'.json']
                  for k,p in actual.items() for field in ('pq','spectral')})
    reduction=check_package('stage',TRANSFER,'r15-index.json',parts,logs)
    require(len(binaries)==6 and len(parts)==18, 'package size')
    require(len({item['exports'] for item in actual.values()})==len(RENDERS),'duplicate treatment')
    mapping = {}
    baseline = read(PREV/'collected/part0/proof.json')
    for key in KEYS:
        pin = audit(key)
        plan = job(key)
        charge = read(receipt(key))
        first = None
        if recovered(key).exists():
            first = read(LOCAL/'rate-limited'/plan['slug'])
            require(first['http']==429 and first['job_sha']==charge['job_sha'] and
                    first['ref']==charge['ref'], 'rejected intent binding')
            charge = read(recovered(key))
            require((D/'LEASE.md').read_text().count(plan['ref']+' · đối soát sau HTTP 429 · CPU')==1,
                    'missing renewed lease')
        ack = read(LOCAL/'submitted'/plan['slug'])
        proof = read(collected(key)/'proof.json')
        remote = read(collected(key)/'remote.json')
        require(pin['source']['revision'] == rev and pin['job'] == plan, 'unregistered revision')
        require(pin['source']['role'] == key and proof['build'] == pin['build'], 'binding')
        require(proof['protocol'] == PROOF and proof.get('index')==plan['index'] and proof['role']==key, 'wrong job')
        require(0 < proof['elapsed'] < LIMIT, 'invalid time')
        require(remote == dict(ref=plan['ref'],version=1,sha256=pin['sha'],private=True,
                               gpu=plan['gpu'],internet=False), 'remote version or hash')
        require(charge['ref']==plan['ref'] and charge['owner']==plan['owner'] and
                charge['job_sha']==pin['sha'] and charge['gpu'] is plan['gpu'], 'ticket')
        require(0<=charge['gpu_active']<=2-int(plan['gpu']) and
                0<=charge['cpu_active']<=5-int(not plan['gpu']), 'capacity')
        require(all(ack[k]==v for k,v in charge.items()) and charge['time']<=ack['acknowledged'], 'acknowledgement')
        device='GPU' if plan['gpu'] else 'CPU'
        lease=(D/'LEASE.md').read_text()
        require(lease.count(plan['ref']+' · '+device)==1 and
                sum(plan['ref'] in l and pin['sha'] in l and charge['time'] in l for l in lease.splitlines())==1,
                'lease')
        if key=='views':
            require(proof==views and proof['revision']==rev and charge['quota']['available_hours']>=1.25,
                    'GPU view registration or quota')
        elif key in RENDERS:
            require(check_wave(key)==proof and proof['revision']==rev,'render binding')
        else:
            require(proof['weights']==baseline['weights'] and proof['numpy']==baseline['numpy'], 'draw mismatch')
            require(pin['source']['exports']=={k:actual[k]['exports'] for k in RENDERS},
                    'export drift')
            require(pin['source']['manifest']==read(LOCAL/'waves-verified.json')['manifest'],'FAD input metadata')
            if key=='summary':
                require(pin['source']['scores']=={k:actual[k]['payload'] for k in RENDERS},'scoring record drift')
                require(pin['source']['parts']==[mapping[f'part{i}'] for i in range(8)], 'input drift')
                require(pin['source']['model_sha']==model and pin['source']['views_sha']==views['payload'],'model mismatch')
                require(pin['source']['reduction']==read(LOCAL/'stage-verified.json')['manifest'],
                        'reduction manifest drift')
                require(proof['payload']==digest(collected(key)/'result.json'), 'reducer payload')
            else:
                i=plan['index']
                require(proof['count']==1250+int(i==0)+100*int(i==7), 'draw count')
                require(proof['payload']==digest(collected(key)/'draws.bin'), 'worker payload')
        mapping[key]=proof['payload']
        cards.append(dict(remote=remote,rejected=first,time=charge['time'],ack=ack['acknowledged'],metadata=pin['meta'],
                          source=pin['source'],proof=proof))
    for owner in PROFILES[1:]:
        events=[v for v in logs if v.get('reader')==owner and v.get('run_id')=='r15' and v.get('scope')=='access']
        require([x['action'] for x in events]==['grant-intent','grant','readback','revoke-intent','revoke','denied'],
                'scope')
        require(all(v['resource']==WAVES and v['protocol']==PROOF and v['role']=='READER' and v['private'] for v in events), 'privilege')
        require(events[2]['can_read'] and waves['time']<=events[0]['time']<=events[-1]['time']<=reduction['time'], 'reader window')
        require(events[-1]['http'] in (403,404) and not events[-1]['can_read'], 'live reader')
        require(all(v['manifest']==read(LOCAL/'waves-verified.json')['manifest'] for v in events),
                'grants bound to different input')
        require(all(v==read(LOCAL/'access'/(owner+'-'+v['action']+'.json')) for v in events),
                'private and published permission receipts differ')
        assigned=[card for card in cards if card['remote']['ref'].split('/')[0]==owner and card['proof']['role'].startswith('part')]
        require(len(assigned)==2 and all(events[2]['time']<=card['time']<=card['ack']<=events[3]['time']
                                         for card in assigned), 'reader assignment or lease time')
    require([c['proof']['role'] for c in cards]==KEYS,'job order')
    elapsed=sum(card['proof']['elapsed'] for card in cards if not card['remote']['gpu'])
    require(0 < elapsed < LIMIT, 'time budget')
    require(0<views['elapsed']<GPU_LIMIT and sum(c['remote']['gpu'] for c in cards)==1, 'GPU budget')
    require(reduction['time']<=cards[-1]['time'], 'premature summary')
    early=read(RUN/'extraction.json')
    require(early==extraction(rev) and early['jobs']==cards[:1],'original extraction')
    return dict(protocol_commit=rev,protocol=PROOF,jobs=cards,extraction=digest(RUN/'extraction.json'),
                prior_training=spec['inputs']['r13_training'],
                waves=waves,stage=reduction,cpu_worker_wall_seconds=elapsed,gpu_seconds=views['elapsed'],
                cost_definition='Sum of worker timers excluding queue and setup, not CPU core hours.')


def check_result(data, spec):
    arms=spec['control_names']+spec['alternatives']
    require(len(arms)==len(set(arms))==159 and len(spec['control_names'])==154, 'grid')
    validate_results(data,spec,proof=PROOF,version='r15',arms=arms)
    tech=data['technical']
    old=read(PRIOR/'result.json')
    require(set(tech['drifts'])==set(old['systems'])==set(spec['frozen_controls']), 'retained policies')
    require(tech['model_sha']==spec['inputs']['residual'] and tech['views_sha']==check_views()['payload'],
            'frozen correction or views')
    cells=comparison_grid(spec)
    require(data['importance']['arms']==cells and [row[-1] for row in cells]==spec['alternatives'],
            'ablation roster')
    require(set(data['importance']['effects'])=={'pq','ssim','kl1000','fad_clap','coverage'},'ablation fields')
    for metric,table in data['importance']['effects'].items():
        require(len(table['cutoff'])==5 and len(table['method'])==9, 'ablation means')
        for key in ('cells','interaction'):
            require(len(table[key])==5 and all(len(row)==9 and all(map(math.isfinite,row)) for row in table[key]),
                    'ablation shape')
        for i,row in enumerate(cells):
            for j,arm in enumerate(row):
                expected=data['systems'][arm][metric] if metric!='coverage' else data['coverage'].get(arm,1.)
                require(table['cells'][i][j]==expected, 'ablation cell')
    expected_pairs={a+'_minus_'+b for a in arms for b in ('A0','M0','t50k0') if b!=a}
    expected_pairs.update(row[-1]+'_minus_'+b for row in cells for b in row[:-1])
    require(set(data['paired_contrasts'])==expected_pairs, 'paired comparison scope')
    for item in data['paired_contrasts'].values():
        lo,hi=item['fad_clap']['paired_percentile_ci95']
        require(math.isfinite(lo) and math.isfinite(hi) and lo<=hi, 'FAD bootstrap')
    require(set(tech['previous_r05'])==set(old['technical']['previous_r05']), 'r05 comparison')
    for name,r in tech['previous_r05'].items():
        require(set(r)==set(old['technical']['previous_r05'][name]), 'anchor fields')
        require(all(0<=v<=spec['technical']['point_tolerance'][k] for k,v in r.items()), 'anchor drift')
    require(tech['resamples_sha256']==read(PREV/'collected/part0/proof.json')['weights'], 'pairing')
    require(all('guard' in v for v in tech['drifts'].values()), 'guard drift')
    for name in old['systems']:
        require(data['gates'][name]==old['gates'][name], 'old point gates')
        require(data['leave_source_out'][name]==old['leave_source_out'][name], 'old sensitivity')
    expected=set(old['coverage'])|{f'{code}{t}k5' for code in spec['modes'] for t in spec['cutoffs']}
    require(set(data['coverage'])==expected and len(expected)==139 and
            all(0<=x<=1 for x in data['coverage'].values()), 'coverage')
    require(not set(DIRECT)&expected, 'unconditional systems')
    for row in cells[:-1]:
        require(len({data['coverage'][a] for a in row})==1,'assignment mismatch')
    for a,v in old['coverage'].items():
        require(data['coverage'][a]==v,'old assignments')
    require(set(tech['legacy'])=={'R0_train_k0','R1_train_k0','R1_matched_k0'},'M3 roster')
    for row in tech['legacy'].values():
        require(all(0<=v<=spec['technical']['point_tolerance'][k] for k,v in row.items()),'M3 drift')
    for group in cells:
        a=group[-1]
        for reference in group[:-1]:
            vals=data['paired_contrasts'][a+'_minus_'+reference]
            require(set(vals)=={'pq','ssim','kl1000','fad_clap'}, 'additional fields')
            require(all(v['valid_draws']==10000 and abs(v['estimate']-(
                data['systems'][a][key]-data['systems'][reference][key]))<1e-10 for key,v in vals.items()),
                'additional paired comparison')
    for row in data['matched'].values():
        require(set(row)=={'simple','m1'}, 'missing frontier')
        for q in row.values():
            require((q['estimate'] is None) == (q['mixture'] is None), 'mixture missing')
            require(math.isfinite(q['conservative_lower']), 'bound')
            require((q['valid_draws']==0) == (q['conditional_ci95'] is None), 'conditional support')
    require(data['decision']['status']=='review_required', 'promoted without review')
    return arms


def main():
    rev,spec=protocol(True)
    proofs=receipts(rev)
    original=collected('summary')/'result.json'
    data=read(original)
    arms=check_result(data,spec)
    rendered=list(rows(data,arms))
    for row in rendered:
        if row['arm'] in DIRECT:
            require(row['retained'] is None, 'unexpected routing')
            row['retained']=1.0
    stream=io.StringIO()
    writer=csv.DictWriter(stream,fieldnames=list(rendered[0]),lineterminator='\n')
    writer.writeheader()
    writer.writerows(rendered)
    hold(RUN/'result.json',original.read_bytes())
    hold(RUN/'receipts.json',(json.dumps(proofs,indent=2,allow_nan=False)+'\n').encode())
    hold(RUN/'policies.csv',stream.getvalue().encode())
    print('verified',len(rendered),len(proofs['jobs']),proofs['cpu_worker_wall_seconds'],digest(original))
    print('Independent review required before interpreting the decision.')


if __name__=='__main__':
    main()
