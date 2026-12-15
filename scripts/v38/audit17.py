"""Receipt, gate, and selection checks only. Never load signals, embeddings, or estimate scores."""
import csv
import io
import json
import math

from .audit import hold, require, rows, validate_results
from .round16 import RUN as PRIOR
from .round17 import (D, PROFILES, KEYS, LIMIT, LOCAL, PROOF, RUN,
                      RENDERS, TRANSFER, WAVES, audit, check_wave, previous,
                      collected, digest, job, protocol, read, receipt, recovered)


def comparisons(spec,arm):
    return [k for k in ['k05','paired','neg','g100k5','n100k5','h100k5',*spec['renders']] if k!=arm]


def permissions(logs,scope,owner,resource,manifest,cards):
    events=[v for v in logs if v.get('reader')==owner and v.get('run_id')=='r17' and v.get('scope')==scope]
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
            and verified['run_id']=='r17' and verified['phase']=='verified' and verified in logs,
            'private stage binding')
    require(digest(manifest)==verified['manifest'], 'package manifest')
    require(read(manifest)==dict(protocol=PROOF,files=files), 'part digests')
    require({f.name for f in folder.iterdir()}=={*files,index,'dataset-metadata.json'}, 'package members')
    require(all(digest(folder/k)==v for k,v in files.items()), 'package file changed')
    return verified


def receipts(rev):
    logs = [json.loads(x) for x in (D/'ACCESS.jsonl').read_text().splitlines()]
    spec=read(RUN/'protocol.json')
    views=spec['inputs']['view_manifest']
    model=spec['inputs']['residual']
    require(spec['compute']['jobs']==KEYS and len(KEYS)==14, 'job manifest')
    require(digest(previous.RUN/'training.json')==spec['inputs']['r13_training'] and
            model==read(previous.RUN/'training.json')['fit_sha256'], 'R13 model binding')
    cards=[]
    actual={k:check_wave(k) for k in RENDERS}
    require(all(item['model_sha']==model and item['views_sha']==views
                for item in actual.values()), 'different weights')
    from .common import stage
    binaries={'a0.bin':read(stage('inputs')/'r06-index.json')['files']['a0.bin']}
    binaries.update({k+'.bin':p['payload']['embeddings.npz'] for k,p in actual.items()})
    waves=check_package('waves',WAVES,'waves17.json',binaries,logs)
    parts={f'part{i}.bin':digest(collected(f'part{i}')/'draws.bin') for i in range(8)}
    parts.update({k+'-'+field+'.bin':p['payload'][field+'.json']
                  for k,p in actual.items() for field in ('pq','spectral')})
    reduction=check_package('stage',TRANSFER,'r17-index.json',parts,logs)
    require(len(binaries)==6 and len(parts)==18, 'package size')
    require(len({item['exports'] for item in actual.values()})==len(RENDERS),'duplicate treatment')
    mapping = {}
    baseline = read(previous.collected('part0')/'proof.json')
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
            require((D/'LEASE.md').read_text().count(plan['ref']+' · đối soát sau HTTP 429 · '+('GPU' if plan['gpu'] else 'CPU'))==1,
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
        require(not plan['gpu'] and not charge['gpu'], 'CPU only')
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
                require(pin['source']['model_sha']==model and pin['source']['views_sha']==views,'model mismatch')
                require(pin['source']['reduction']==read(LOCAL/'stage-verified.json')['manifest'],
                        'reduction manifest drift')
                require(proof['payload']==digest(collected(key)/'result.json'), 'reducer payload')
                require(pin['source']['r16_result']==digest(PRIOR/'result.json') and
                        pin['source']['r16_receipts']==digest(PRIOR/'receipts.json'),'R16 provenance')
            else:
                i=plan['index']
                require(proof['count']==1250+int(i==0)+100*int(i==7), 'draw count')
                require(proof['payload']==digest(collected(key)/'draws.bin'), 'worker payload')
        mapping[key]=proof['payload']
        cards.append(dict(remote=remote,rejected=first,time=charge['time'],ack=ack['acknowledged'],metadata=pin['meta'],
                          source=pin['source'],proof=proof))
    for owner in PROFILES[1:]:
        events=permissions(logs,'access',owner,WAVES,waves['manifest'],cards)
        require(waves['time']<=events[0]['time']<=events[-1]['time']<=reduction['time'],'reader window')
    require([c['proof']['role'] for c in cards]==KEYS,'job order')
    elapsed=sum(card['proof']['elapsed'] for card in cards if not card['remote']['gpu'])
    require(0 < elapsed < LIMIT,'registered CPU budget')
    require(reduction['time']<=cards[-1]['time'], 'premature summary')
    return dict(protocol_commit=rev,protocol=PROOF,jobs=cards,views_sha=views,
                prior_training=spec['inputs']['r13_training'],
                waves=waves,stage=reduction,cpu_worker_wall_seconds=elapsed,gpu_seconds=0,
                cost_definition='Worker elapsed time excluding queue and setup. Per-process times are not core hours.')


def check_spatial(data):
    groups=data['spatial']
    require(set(groups)=={'all','stereo'},'spatial cohorts')
    keys={'mid_loss','side_loss','excess_loss','raw_p','raw_f','raw_f_minus_p',
          'teacher_signed','teacher_covariance'}
    for arm in RENDERS:
        keys.update(arm+'_'+k for k in ('signed','absolute','covariance','cov_vs_A0'))
    for a,b in (('e100k5','b100k5'),('e100k5','power17'),('b100k5','teacher17')):
        keys.update(a+'_minus_'+b+'_'+k for k in ('covariance','signed','absolute'))
    for name,n,m in (('all',560,80),('stereo',81,47)):
        if name=='stereo':
            keys.update(k+'_error_vs_g' for k in RENDERS)
            keys.update(('side_at_p','side_at_f','side_at_power','cross_interaction'))
        group=groups[name]
        require(group['sources']==m and group['clips']==n and set(group['summaries'])==keys,'cohort')
        for metric,row in group['summaries'].items():
            require(row['omissions']==m and row['valid_draws']==10000 and
                    math.isfinite(row['estimate']) and row['omit_min']<=row['omit_max'],'diagnostic '+metric)
            if row['ci95'] is not None:
                lo,hi=row['ci95']
                require(math.isfinite(lo) and math.isfinite(hi) and lo<=hi,'diagnostic interval')
            if metric in ('side_loss','mid_loss','teacher_covariance') or metric in {
                    k+'_covariance' for k in RENDERS}:
                require(0<=row['estimate']<=1+1e-5,'normalized range')
        def value(k):
            return group['summaries'][k]['estimate']
        require(abs(value('excess_loss')-value('side_loss')+value('mid_loss'))<1e-9,'cancellation contrast')
        if name=='stereo':
            require(abs(value('side_at_f')-value('b100k5_error_vs_g'))<1e-10,'stereo contrast')
            require(abs(value('side_at_f')-value('side_at_p')-value('cross_interaction'))<1e-10,
                    'stereo interaction')
    require(set(data['interaction'])=={'pq','ssim','kl1000','fad_clap'},'factorial contrasts')
    for field,row in data['interaction'].items():
        def delta(a,b):
            return data['systems'][a][field]-data['systems'][b][field]
        require(row['valid_draws']==10000 and abs(row['estimate']-delta('b100k5','g100k5')
                +delta('neg','reverse17'))<1e-10,'factorial estimate')


def check_result(data, spec):
    arms=spec['control_names']+spec['alternatives']
    require(len(arms)==len(set(arms))==169 and len(spec['control_names'])==167, 'grid')
    validate_results(data,spec,proof=PROOF,version='r17',arms=arms)
    tech=data['technical']
    old=read(PRIOR/'result.json')
    require(set(tech['drifts'])==set(old['systems'])==set(spec['frozen_controls']), 'retained policies')
    require(tech['model_sha']==spec['inputs']['residual'] and tech['views_sha']==spec['inputs']['view_manifest'],
            'frozen correction and view hashes')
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
    check_spatial(data)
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
