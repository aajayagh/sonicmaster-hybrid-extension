"""Receipt, gate, and selection checks only. Never load signals, embeddings, or estimate scores."""
import csv
import io
import json
import math

from .audit import hold, require, rows, validate_results
from .round11 import LOCAL as PREV, RUN as PRIOR
from .round13 import (D, KEYS, LIMIT, LOCAL, PROFILES, PROOF, RUN,
                      RENDERS, WAVES, audit, check_wave, collected, digest, job, protocol, read, receipt)


def receipts(rev):
    logs = [json.loads(x) for x in (D/'ACCESS.jsonl').read_text().splitlines()]
    from .training13 import inspect
    training=inspect(rev,read(RUN/'protocol.json'))
    require(training==read(RUN/'training.json'),'training record changed')
    cards=list(training['jobs'])
    actual={k:check_wave(k) for k in RENDERS}
    require(all(item['model_sha']==training['fit_sha256'] for item in actual.values()),'different weights')
    require(len({item['exports'] for item in actual.values()})==len(RENDERS),'duplicate treatment')
    mapping = {}
    baseline = read(PREV/'collected/part0/proof.json')
    for key in KEYS[len(training['jobs']):]:
        pin = audit(key)
        plan = job(key)
        from .round13 import recovered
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
                               gpu=False,internet=False), 'remote version or hash')
        require(charge['ref']==plan['ref'] and charge['owner']==plan['owner'] and
                charge['job_sha']==pin['sha'] and charge['gpu'] is False, 'ticket')
        require(0 <= charge['gpu_active'] <= 2 and 0 <= charge['cpu_active'] < 5, 'capacity')
        require(all(ack[k]==v for k,v in charge.items()), 'acknowledgement')
        require((D/'LEASE.md').read_text().count(plan['ref']+' · CPU')==1, 'lease')
        if key in RENDERS:
            require(check_wave(key)==proof and proof['revision']==rev,'render binding')
        else:
            require(proof['weights']==baseline['weights'] and proof['numpy']==baseline['numpy'], 'draw mismatch')
            require(pin['source']['exports']=={k:actual[k]['exports'] for k in RENDERS},
                    'export drift')
            require(pin['source']['manifest']==read(LOCAL/'waves-verified.json')['manifest'],'FAD input metadata')
            if key=='summary':
                require(pin['source']['scores']=={k:actual[k]['payload'] for k in RENDERS},'scoring record drift')
                require(pin['source']['parts']==[mapping[f'part{i}'] for i in range(8)], 'input drift')
                require(pin['source']['model_sha']==training['fit_sha256'],'model mismatch')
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
        events=[v for v in logs if v.get('reader')==owner and v.get('run_id')=='r13' and v.get('scope')=='access']
        require([x['action'] for x in events]==['grant-intent','grant','readback','revoke-intent','revoke','denied'],
                'scope')
        require(all(v['resource']==WAVES and v['protocol']==PROOF and v['role']=='READER' and v['private'] for v in events), 'privilege')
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
    return dict(protocol_commit=rev,protocol=PROOF,jobs=cards,training=digest(RUN/'training.json'),
                cpu_worker_wall_seconds=elapsed,gpu_seconds=training['gpu_seconds'],
                cost_definition='Sum of worker timers excluding queue and setup, not CPU core hours.')


def check_result(data, spec):
    arms=spec['control_names']+spec['alternatives']
    require(len(arms)==len(set(arms))==134, 'grid')
    validate_results(data,spec,proof=PROOF,version='r13',arms=arms)
    tech=data['technical']
    old=read(PRIOR/'result.json')
    require(set(tech['drifts'])==set(old['systems']), 'retained policies')
    require(tech['model_sha']==read(RUN/'training.json')['fit_sha256'],'learned weights')
    require(data['importance']['arms']==[[f'{c}{t}k5' for c in 'tvwceiy'] for t in spec['cutoffs']],
            'ablation roster')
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
    require(len(data['coverage'])==119 and all(0<=x<=1 for x in data['coverage'].values()), 'coverage')
    for t in spec['cutoffs']:
        require(len({data['coverage'][f'{c}{t}k5'] for c in ('t','v','w','c','e','i','y')})==1,'assignment mismatch')
    require(set(tech['legacy'])=={'R0_train_k0','R1_train_k0','R1_matched_k0'},'M3 roster')
    for row in tech['legacy'].values():
        require(all(0<=v<=spec['technical']['point_tolerance'][k] for k,v in row.items()),'M3 drift')
    for a in spec['alternatives']:
        for reference in (code+a[1:] for code in ('t','v','w','c','e','i')):
            vals=data['paired_contrasts'][a+'_minus_'+reference]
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
