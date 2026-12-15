"""Receipt, gate, and selection checks only. Never load signals, embeddings, or estimate scores."""
import csv
import io
import json
import math

from .audit import hold, require, rows, validate_results
from .round08 import LOCAL as PREV, RUN as PRIOR
from .round10 import (D, KEYS, LIMIT, LOCAL, PROFILES, PROOF, RUN,
                      audit, check_fit, collected, digest, job, protocol, read, receipt)


def receipts(rev):
    logs = [json.loads(x) for x in (D/'ACCESS.jsonl').read_text().splitlines()]
    cards = []
    mapping = {}
    baseline = read(PREV/'collected/part0/proof.json')
    for key in KEYS:
        pin = audit(key)
        plan = job(key)
        from .round10 import recovered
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
        require(proof['protocol'] == PROOF and proof['index'] == plan['index'], 'wrong job')
        require(0 < proof['elapsed'] < LIMIT, 'invalid time')
        require(remote == dict(ref=plan['ref'],version=1,sha256=pin['sha'],private=True,
                               gpu=False,internet=False), 'remote version or hash')
        require(charge['ref']==plan['ref'] and charge['owner']==plan['owner'] and
                charge['job_sha']==pin['sha'] and charge['gpu'] is False, 'ticket')
        require(0 <= charge['gpu_active'] <= 2 and 0 <= charge['cpu_active'] < 5, 'capacity')
        require(all(ack[k]==v for k,v in charge.items()), 'acknowledgement')
        require((D/'LEASE.md').read_text().count(plan['ref']+' · CPU')==1, 'lease')
        if key=='fit':
            require(check_fit()==proof,'training binding')
            models=read(collected('fit')/'models.json')
            require(set(models['models'])=={'a','q'},'model family')
            require(all(len(r['trees'])==64 for r in models['models'].values()),'trees')
            require(set(models['thresholds'])=={'a','q','l'},'cutoff families')
            require(all(len(v)==4 and all(math.isfinite(t) for t in v) and sorted(v)==v
                        for v in models['thresholds'].values()),'training cutoffs')
        else:
            require(proof['weights']==baseline['weights'] and proof['numpy']==baseline['numpy'], 'draw mismatch')
            require(pin['source']['routes']==mapping['fit'] and
                    pin['source']['models']==read(collected('fit')/'proof.json')['models'],'decision drift')
            if key=='summary':
                require(pin['source']['parts']==[mapping[f'part{i}'] for i in range(8)], 'input drift')
                require(proof['payload']==digest(collected(key)/'result.json'), 'reducer payload')
            else:
                i=plan['index']
                require(proof['count']==1250+int(i==0)+100*int(i==7), 'draw count')
                require(proof['payload']==digest(collected(key)/'draws.bin'), 'worker payload')
        mapping[key]=proof['payload']
        cards.append(dict(remote=remote,rejected=first,time=charge['time'],ack=ack['acknowledged'],metadata=pin['meta'],
                          source=pin['source'],proof=proof))
    for owner in PROFILES[1:]:
        events=[v for v in logs if v.get('reader')==owner and v.get('run_id')=='r10' and v.get('scope')!='validation']
        require([x['action'] for x in events]==['grant-intent','grant','readback','revoke-intent','revoke','denied'],
                'scope')
        require(all(v['protocol']==PROOF and v['role']=='READER' and v['private'] for v in events), 'privilege')
        require(events[-1]['http'] in (403,404) and not events[-1]['can_read'], 'live reader')
    elapsed=sum(card['proof']['elapsed'] for card in cards)
    require(0 < elapsed < LIMIT, 'time budget')
    return dict(protocol_commit=rev,protocol=PROOF,jobs=cards,cpu_worker_wall_seconds=elapsed,gpu_seconds=0,
                cost_definition='Sum of worker timers excluding queue and setup, not CPU core hours.')


def check_result(data, spec):
    arms=spec['control_names']+spec['alternatives']
    require(len(arms)==len(set(arms))==99, 'grid')
    validate_results(data,spec,proof=PROOF,version='r10',arms=arms)
    tech=data['technical']
    old=read(PRIOR/'result.json')
    require(set(tech['drifts'])==set(old['systems']), 'retained policies')
    require(set(tech['previous_r05'])==set(old['technical']['previous_r05']), 'r05 comparison')
    for name,r in tech['previous_r05'].items():
        require(set(r)==set(old['technical']['previous_r05'][name]), 'anchor fields')
        require(all(0<=v<=spec['technical']['point_tolerance'][k] for k,v in r.items()), 'anchor drift')
    require(tech['resamples_sha256']==read(PREV/'collected/part0/proof.json')['weights'], 'pairing')
    require(all('guard' in v for v in tech['drifts'].values()), 'guard drift')
    for name in old['systems']:
        require(data['gates'][name]==old['gates'][name], 'old point gates')
        require(data['leave_source_out'][name]==old['leave_source_out'][name], 'old sensitivity')
    require(len(data['coverage'])==91 and all(0<=x<=1 for x in data['coverage'].values()), 'coverage')
    for t in spec['coverages']:
        require(data['coverage'][f'q{t}k5']==data['coverage'][f'q{t}k0'], 'different assignment')
    require(set(tech['legacy'])=={'R0_train_k0','R1_train_k0','R1_matched_k0'},'M3 roster')
    for row in tech['legacy'].values():
        require(all(0<=v<=spec['technical']['point_tolerance'][k] for k,v in row.items()),'M3 drift')
    for a in spec['alternatives']:
        for reference in ('R1_train_k0','R1_matched_k0','t75k5'):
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
    print(data['decision'])


if __name__=='__main__':
    main()
