"""Receipt, gate, and selection checks only. Never load signals, embeddings, or estimate scores."""
import csv
import io
import json
import math

from .audit import hold, require, rows, validate_results
from .round20 import RUN as PRIOR
from .round21 import (D, READERS, KEYS, LIMIT, LOCAL, PROOF, RUN,
                      RENDERS, TRANSFER, WAVES, audit, check_wave, predictors, previous,
                      collected, digest, job, protocol, read, receipt, recovered, correction,
                      RECOVERY_HASH, UNMETERED_RESERVE, renewed, two_denials, after_capacity, recovery_basis, restored)


def comparisons(spec,arm):
    return [k for k in ['k05','paired','neg','g100k5','n100k5','h100k5','b100k5','e100k5','f100k5','time20','free20',*spec['renders']] if k!=arm]


def permissions(logs,scope,owner,resource,manifest,cards):
    events=[v for v in logs if v.get('reader')==owner and v.get('run_id')=='r21' and v.get('scope')==scope]
    require([x['action'] for x in events]==['grant-intent','grant','readback','revoke-intent','revoke','denied'],
            'permission sequence')
    require(all(v['resource']==resource and v['protocol']==PROOF and v['role']=='READER'
                and v['private'] and v['manifest']==manifest for v in events),'resource or privilege')
    require(events[2]['can_read'] and events[1]['verified'] and events[4]['verified'] and
            events[1]['signature']==events[4]['signature'] and events[-1]['http'] in (403,404)
            and not events[-1]['can_read'],'grant or denial')
    require(all(v==read(LOCAL/scope/(owner+'-'+v['action']+'.json')) for v in events),'published receipts')
    assigned=[card for card in cards if card['remote']['ref'].split('/')[0]==owner]
    expected=[key for key in KEYS if job(key)['owner']==owner]
    require([v['proof']['role'] for v in assigned]==expected and len(assigned)>0,'owner allocation')
    require(all(events[2]['time']<=card['time']<=card['ack']<=events[3]['time'] for card in assigned),
            'assignment outside read window')
    return events


def check_package(name,target,index,files,logs):
    verified = read(LOCAL/(name+'-verified.json'))
    folder = LOCAL/'stage'/target.split('/')[1]
    manifest = folder/index
    require(verified['private'] and verified['target']==target and verified['protocol']==PROOF
            and verified['run_id']=='r21' and verified['phase']=='verified' and verified in logs,
            'private stage binding')
    require(digest(manifest)==verified['manifest'], 'package manifest')
    require(read(manifest)==dict(protocol=PROOF,files=files), 'part digests')
    require({f.name for f in folder.iterdir()}=={*files,index,'dataset-metadata.json'}, 'package members')
    require(all(digest(folder/k)==v for k,v in files.items()), 'package file changed')
    return verified


def receipts(rev):
    logs = [json.loads(x) for x in (D/'ACCESS.jsonl').read_text().splitlines()]
    spec=read(RUN/'protocol.json')
    networks=predictors()
    model=spec['inputs']['residual']
    require(spec['compute']['jobs']==KEYS and len(KEYS)==14, 'job manifest')
    require(digest(previous.RUN/'training.json')==spec['inputs']['r13_training'] and
            model==read(previous.RUN/'training.json')['fit_sha256'], 'R13 model binding')
    cards=[]
    actual={k:check_wave(k) for k in RENDERS}
    require(all(item['model_sha']==model and item['network_sha']==networks.get(item['predictor'])
                for item in actual.values()), 'different weights')
    from .common import stage
    binaries={'a0.bin':read(stage('inputs')/'r06-index.json')['files']['a0.bin']}
    binaries.update({k+'.bin':p['payload']['embeddings.npz'] for k,p in actual.items()})
    waves=check_package('waves',WAVES,'waves21.json',binaries,logs)
    parts={f'part{i}.bin':digest(collected(f'part{i}')/'draws.bin') for i in range(8)}
    parts.update({k+'-'+field+'.bin':p['payload'][field+'.json']
                  for k,p in actual.items() for field in ('pq','spectral')})
    reduction=check_package('stage',TRANSFER,'r21-index.json',parts,logs)
    require(len(binaries)==6 and len(parts)==18, 'package size')
    require(len({item['exports'] for item in actual.values()})==len(RENDERS),'duplicate treatment')
    mapping = {}
    baseline = read(previous.collected('part0')/'proof.json')
    for key in KEYS:
        pin = audit(key)
        plan = job(key)
        charge = read(receipt(key))
        first = second = None
        if recovered(key).exists():
            first = read(LOCAL/'rate-limited'/plan['slug'])
            require(first['http']==429 and first['job_sha']==charge['job_sha'] and
                    first['ref']==charge['ref'], 'rejected intent binding')
            charge = read(recovered(key))
            require((D/'LEASE.md').read_text().count(plan['ref']+' · đối soát sau HTTP 429 · '+('GPU' if plan['gpu'] else 'CPU'))==1,
                    'missing renewed lease')
        if renewed(key).exists():
            second=two_denials(key)
            require(charge['time']>second['time'] and
                    (D/'LEASE.md').read_text().count(plan['ref']+' · kiểm lại sau hai HTTP 429 · CPU')==1,
                    'second refusal and active lease')
        basis={}
        if recovered(key)==restored(key):
            from . import service21
            basis=service21.verify(key)
            require(all(charge[k]==v for k,v in basis.items()) and
                    charge['time']>basis['same_inputs']['acknowledged'] and
                    (D/'LEASE.md').read_text().count(plan['ref']+service21.LABEL)==1,
                    'unverified same-source lease')
        elif recovered(key)==after_capacity(key):
            basis=recovery_basis(key)
            require(all(charge[k]==v for k,v in basis.items()) and
                    charge['time']>basis['admission']['acknowledged'] and
                    (D/'LEASE.md').read_text().count(plan['ref']+' · cấp lại sau khi chủ nhận screen06 · CPU')==1,
                    'new admission, order or third rejection')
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
        require(not plan['gpu'] and not charge['gpu'],'CPU only')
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
                require(pin['source']['model_sha']==model and pin['source']['networks']==networks,'model mismatch')
                require(pin['source']['reduction']==read(LOCAL/'stage-verified.json')['manifest'],
                        'reduction manifest drift')
                require(proof['payload']==digest(collected(key)/'result.json'), 'reducer payload')
                require(pin['source']['r20_result']==digest(PRIOR/'result.json') and
                        pin['source']['r20_receipts']==digest(PRIOR/'receipts.json'),'R20 provenance')
            else:
                i=plan['index']
                require(proof['count']==1250+int(i==0)+100*int(i==7), 'draw count')
                require(proof['payload']==digest(collected(key)/'draws.bin'), 'worker payload')
        mapping[key]=proof['payload']
        cards.append(dict(remote=remote,rejected=first,rejected_again=second,**basis,time=charge['time'],ack=ack['acknowledged'],metadata=pin['meta'],
                          source=pin['source'],proof=proof))
    for owner in READERS:
        events=permissions(logs,'access',owner,WAVES,waves['manifest'],cards)
        require(waves['time']<=events[0]['time']<=events[-1]['time']<=reduction['time'],'reader window')
    require([c['proof']['role'] for c in cards]==KEYS,'job order')
    elapsed=sum(card['proof']['elapsed'] for card in cards if not card['remote']['gpu'])
    amendment=correction(True)
    require(sum(c['remote']['ref']==amendment['ref'] for c in cards)==1,'repair count')
    require(not any(c['remote']['ref']==amendment['old_ref'] for c in cards),'failed role used')
    require(0 < elapsed < LIMIT-UNMETERED_RESERVE,'CPU budget')
    gpu=sum(c['proof']['elapsed'] for c in cards if c['remote']['gpu'])
    require(gpu==0 and reduction['time']<=cards[-1]['time'],'GPU or premature summary')
    require(networks=={'fitboth':spec['inputs']['fitboth']},'frozen quantiles')
    return dict(protocol_commit=rev,protocol=PROOF,jobs=cards,amendment=RECOVERY_HASH,
                failure=amendment['failure'],unmetered_reserve_seconds=UNMETERED_RESERVE,
                level_training=spec['inputs']['r16_training'],
                prior_training=spec['inputs']['r13_training'],
                waves=waves,stage=reduction,cpu_worker_wall_seconds=elapsed,gpu_seconds=gpu,networks=networks,
                cost_definition='Sum of worker timers excluding queue and setup, not CPU core hours.')


def check_result(data, spec):
    arms=spec['control_names']+spec['alternatives']
    require(len(arms)==len(set(arms))==184 and len(spec['control_names'])==183, 'grid')
    validate_results(data,spec,proof=PROOF,version='r21',arms=arms)
    tech=data['technical']
    old=read(PRIOR/'result.json')
    require(set(tech['drifts'])==set(old['systems'])==set(spec['frozen_controls']), 'retained policies')
    require(tech['model_sha']==spec['inputs']['residual'] and tech['networks']==predictors(),
            'frozen correction and network hashes')
    expected_pairs={a+'_minus_'+b for a in arms for b in ('A0','M0','t50k0') if b!=a}
    expected_pairs.update(a+'_minus_'+b for a in spec['renders'] for b in comparisons(spec,a))
    require(set(data['paired_contrasts'])==expected_pairs,'contrast roster')
    effects=spec['importance']['effects']
    require(set(data['importance'])==set(effects),'ablation roster')
    for name,(a,b) in effects.items():
        entry=data['importance'][name]
        require(entry['arms']==[a,b],'ablation order')
        reported=data['paired_contrasts'][a+'_minus_'+b]
        require(set(entry['difference'])==set(reported),'ablation fields')
        for field,v in entry['difference'].items():
            require(abs(v-reported[field]['estimate'])<1e-10,'ablation mismatch')
    require(set(data['interaction'])=={'pq','ssim','kl1000','fad_clap'},'interaction roster')
    for key,item in data['interaction'].items():
        points=data['systems']
        expected=(points['balance21'][key]-points['band21'][key])-(points['frame21'][key]-points['n100k5'][key])
        require(abs(item['estimate']-expected)<1e-10 and item['valid_draws']==10000,'interaction mismatch')
        lower,upper=item['paired_percentile_ci95' if key=='fad_clap' else 'ci95']
        require(math.isfinite(lower) and math.isfinite(upper) and lower<=upper,'interaction interval')
    for item in data['paired_contrasts'].values():
        lo,hi=item['fad_clap']['paired_percentile_ci95']
        require(math.isfinite(lo) and math.isfinite(hi) and lo<=hi, 'FAD bootstrap')
    require(set(tech['previous_r05'])==set(old['technical']['previous_r05']), 'r05 comparison')
    for name,r in tech['previous_r05'].items():
        require(set(r)==set(old['technical']['previous_r05'][name]), 'anchor fields')
        require(all(0<=v<=spec['technical']['point_tolerance'][k] for k,v in r.items()), 'anchor drift')
    require(tech['resamples_sha256']==read(previous.collected('part0')/'proof.json')['weights'], 'pairing')
    require(all('guard' in v for v in tech['drifts'].values()), 'guard drift')
    for name in old['systems']:
        require(data['gates'][name]==old['gates'][name], 'old point gates')
        require(data['leave_source_out'][name]==old['leave_source_out'][name], 'old sensitivity')
    require(data['coverage']==old['coverage'] and not set(RENDERS)&set(data['coverage']),
            'unconditional processing or historical assignments')
    require(set(tech['legacy'])=={'R0_train_k0','R1_train_k0','R1_matched_k0'},'M3 roster')
    for row in tech['legacy'].values():
        require(all(0<=v<=spec['technical']['point_tolerance'][k] for k,v in row.items()),'M3 drift')
    for a in spec['renders']:
        for reference in comparisons(spec,a):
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
        if row['arm'] in RENDERS:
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
