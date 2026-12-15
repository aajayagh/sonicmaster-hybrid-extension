"""Coordinator audit and lossless tables for one r06 receipt. No model or score estimation."""
import csv
import io
import json
import math

from .common import ARMS, D, LOCAL, PAPER, PROOF, R, RUN, descriptor, digest, read, validate
from .dispatch import audit, outputs, rec, slug


def require(valid, what):
    if not valid:
        raise ValueError(what)


def hold(path, payload):
    from scripts.v37.remote import check
    check()
    if path.exists():
        require(path.read_bytes() == payload, path.name)
    else:
        with path.open('xb') as f:
            f.write(payload)


def validate_results(data, spec, *, proof=PROOF, version='r06', arms=ARMS):
    require(data['protocol'] == proof and data['version'] == version, 'wrong version')
    require([data[k] for k in ('sources','clips','draws','seed')] == [80,560,10000,42], 'sample')
    require(data['technical']['passed'] is True and data['technical']['checks'] == 5, 'technical hold')
    for values in data['technical']['drifts'].values():
        require(all(0 <= v <= spec['technical']['point_tolerance'][m] for m,v in values.items()), 'drift')
    require(set(data['systems']) == set(arms) == set(data['guards']) == set(data['gates']), 'arms')
    require(set(data['matched']) == set(spec['alternatives']), 'grid')
    ref = read(R/'env_result.json')
    old = ref['guards']['M2']['attributes']
    sources = {s.rsplit('_',1)[0] for s in read(R/'c3b/pq.json')['ids']}
    for arm in arms:
        attrs = data['guards'][arm]
        require(set(attrs) == set(old) and len(attrs) == 15, 'tags')
        for name,r in attrs.items():
            q = old[name]
            require((r['n'],r['sources'],r['eligible']) == (q['n'],q['sources'],q['eligible']), 'denominator')
            require(set(r['leave_source_out']) == set(q['leave_source_out']), 'guard sources')
            require(math.isfinite(r['guard']) and r['violated'] == (r['eligible'] and r['guard'] > .05), 'guard')
        flags = data['gates'][arm]
        require(set(flags['violations']) == {k for k,r in attrs.items() if r['violated']}, 'failed guard list')
        require(set(data['leave_source_out'][arm]) == sources, 'one omission per source')
        require(flags['passed'] == (not flags['violations'] and all(flags[k] for k in ('pq','ssim','kl'))), 'gate')
        for control in ('A0','M0','t50k0'):
            if control == arm:
                continue
            row = data['paired_contrasts'][arm+'_minus_'+control]
            require(set(row) == {'pq','ssim','kl1000','fad_clap'}, 'metric set')
            for k, item in row.items():
                require(item['valid_draws'] == 10000 and math.isfinite(item['estimate']), 'draw count')
                require(math.isclose(item['estimate'],data['systems'][arm][k]-data['systems'][control][k],
                                     abs_tol=1e-10,rel_tol=0), 'contrast direction')
                if item['ci95'] is not None:
                    lo,hi = item['ci95']
                    require(math.isfinite(lo) and math.isfinite(hi) and lo <= hi, 'limits')
            if control=='A0':
                require(flags['pq'] == (row['pq']['estimate'] >= -.05), 'PQ margin')
                require(flags['ssim'] == (row['ssim']['estimate'] >= .12), 'SSIM margin')
                require(flags['kl'] == (data['systems'][arm]['kl1000'] <= 1.05*data['systems']['A0']['kl1000']), 'KL')
    eligible = []
    for arm, variants in data['matched'].items():
        for label, q in variants.items():
            require(q['valid_draws']+q['undefined']==10000 and set(q['leave_source_out'])==sources,'overlap')
            require(q['supported'] == (q['estimate'] is not None and q['valid_draws']>=9500), 'support')
            if q['mixture']:
                mix = q['mixture']
                controls = spec['control_names'] if label=='simple' else ['M0','r0.25','r0.5','r0.75','r1']
                require(mix['left'] in controls and mix['right'] in controls and
                        0 <= mix['prob_right'] <= 1, 'invalid bracketing')
                left,right = (data['systems'][mix[k]]['pq'] for k in ('left','right'))
                require(min(left,right) <= data['systems'][arm]['pq'] <= max(left,right), 'extrapolation')
        q = variants['simple']
        if q['supported'] and q['conservative_lower'] > 0 and data['gates'][arm]['passed']:
            eligible.append(arm)
    # Single-system protocols have no cutoff or exponent tie breaker.
    if len(eligible)>1:
        eligible.sort(key=lambda k:(-data['matched'][k]['simple']['conservative_lower'],-data['systems'][k]['ssim'],
                                    int(k.split('k')[-1]),int(k.split('k')[0][1:])))
    require(data['decision']['eligible']==eligible and data['decision']['proposed']==next(iter(eligible),None),
            'selection violation')


def receipts():
    logs = [json.loads(x) for x in (D/'ACCESS.jsonl').read_text().splitlines()]
    parts, cards = [], []
    for key in [f'part{i}' for i in range(8)]+['summary']:
        route, ticket, result = audit(key), read(rec(key)), read(outputs(key)/'proof.json')
        require(ticket['job_sha']==route['sha'] and ticket['gpu'] is False, 'submitted job drift')
        require(route['build']==result['build'] and result['protocol']==PROOF, 'result drift')
        require(route['owner']==ticket['owner'] and ticket['ref']==route['owner']+'/'+slug(key), 'account')
        require(read(LOCAL/'submitted'/slug(key))['job_sha']==ticket['job_sha'], 'missing acknowledgement')
        if key != 'summary':
            i = int(key[4:])
            require(route['part']==descriptor(i) and result['index']==i, 'part')
            require(result['count']==1250+int(i==0)+100*int(i==7),'sample size')
            require(result['draws_sha256']==digest(outputs(key)/'draws.bin'), 'raw file checksum')
            parts.append(result)
        else:
            require(result['result_sha256']==digest(outputs(key)/'result.json'), 'aggregate hash')
        cards.append(dict(ref=ticket['ref'],time=ticket['time'],gpu=ticket['gpu'],kernel=ticket['job_sha'],
                          metadata=route['meta'],proof=result,source=route['source']))
    require(len({p['weights'] for p in parts})==1 and len({p['numpy'] for p in parts})==1, 'paired identity')
    for owner in {c['ref'].split('/')[0] for c in cards}-{'maitvng'}:
        rows = [v for v in logs if v.get('reader')==owner and v.get('run_id','r06')=='r06'
                and v['resource'].endswith('r06-emb-v1')]
        require([v['action'] for v in rows]==['grant-intent','grant','readback','revoke-intent','revoke','denied'],
                'reader lifecycle')
        require(rows[-1]['http'] in (403,404) and not rows[-1]['can_read'], 'live lease')
    elapsed = sum(c['proof']['elapsed'] for c in cards)
    require(0 < elapsed < 12*3600, 'cost')
    return dict(protocol_commit=PAPER, protocol=PROOF, jobs=cards, cpu_worker_wall_seconds=elapsed,
                gpu_seconds=0, cost_definition='Sum of in-worker timers. Excludes queue and platform setup. Not billed CPU core hours.')


def rows(d, arms=ARMS):
    for arm in arms:
        flags = d['gates'][arm]
        out = {'arm':arm, **d['systems'][arm], 'retained':d['coverage'].get(arm),
               'absolute_pass':flags['passed'], 'failed_guards':','.join(flags['violations'])}
        for label in ('simple','m1'):
            q = d['matched'].get(arm,{}).get(label,{})
            lo,hi = q.get('conditional_ci95') or (None,None)
            out.update({label+'_'+k:v for k,v in {
                'gap':q.get('estimate'),'low95':lo,'high95':hi,'valid':q.get('valid_draws'),
                'adjusted_lower':q.get('conservative_lower')}.items()})
        yield out


def main():
    spec = validate()
    original = outputs('summary')/'result.json'
    data = read(original)
    proofs = receipts()
    validate_results(data,spec)
    hold(RUN/'result.json', original.read_bytes())
    hold(RUN/'receipts.json',(json.dumps(proofs,indent=2,allow_nan=False)+'\n').encode())
    stream = io.StringIO()
    rendered = list(rows(data))
    writer = csv.DictWriter(stream, fieldnames=list(rendered[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rendered)
    hold(RUN/'policies.csv',stream.getvalue().encode())
    print('verified',len(rendered),len(proofs['jobs']),proofs['cpu_worker_wall_seconds'],digest(original))
    print(data['decision'])


if __name__ == '__main__':
    main()
