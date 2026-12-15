"""Verify the R12 technical outcome independently of the paired quality analysis."""
from datetime import datetime
import json
import re

from . import repair12_dispatch as repair, round12 as base
from .audit import hold, require
from .common import D, digest, read, git
from .r12_inputs import checked_attempts, effective, selected


def audit():
    rev, cfg = repair.protocol(True)
    original, spec = base.protocol(True)
    check_time = datetime.fromisoformat(git('log', '-1', '--format=%cI', rev))
    lease = (D/'LEASE.md').read_text().splitlines()
    jobs = []
    for key in base.RENDERS:
        plan = base.job(key)
        pin = base.audit(key)
        proof = base.check_wave(key)
        remote = read(base.collected(key)/'remote.json')
        require(remote == dict(ref=plan['ref'], version=1, sha256=pin['sha'], private=True,
                               gpu=False, internet=False), 'original worker')
        require(proof['revision'] == pin['source']['revision'] == original, 'revision')
        require(proof['build'] == pin['build'] and proof['role'] == key, 'worker binding')
        ticket = read(base.receipt(key))
        ack = read(base.LOCAL/'submitted'/plan['slug'])
        require(all(ack[k] == v for k,v in ticket.items()), 'launch record')
        require(ticket['job_sha'] == pin['sha'] and ticket['ref'] == plan['ref'], 'render ticket')
        require(ticket['gpu'] is False and ticket['cpu_active'] < 5 and ticket['gpu_active'] <= 2, 'capacity')
        jobs.append(dict(remote=remote, proof=proof, metadata=pin['meta'],
                         time=ticket['time'], ack=ack['acknowledged']))
    site, attempts = checked_attempts()
    require(1 <= len(attempts) <= 3, 'allocation count')
    require(not any((repair.BASE/str(i)).exists() for i in range(len(attempts)+1, 4)), 'extra attempt')
    for i,report in enumerate(attempts, 1):
        root = repair.BASE/str(i)
        proof = report['proof']
        require(proof['revision'] == rev and proof['versions'] == spec['software'], 'repair revision')
        require(check_time <= datetime.fromisoformat(report['time']), 'registration chronology')
        require(proof['accepted'] == (site is not None and i == len(attempts)), 'first pass only')
        require(proof['scored'] == (14 if proof['accepted'] else 0), 'premature scoring')
        if not proof['accepted']:
            require(not (root/'collected/corrected').exists() and not proof['corrected'], 'unexpected scores')
        detail = report['diagnostics']
        for arm in cfg['roles']:
            require(sorted(detail['original'][arm]) == cfg['failed_ids'], 'unregistered repair')
            require(sorted(detail['files'][arm]) == cfg['failed_ids'], 'rerendered IDs')
        report['receipt_sha256'] = digest(root/'collected/repair-proof.json')
    for entry in jobs + attempts:
        ref = entry['remote']['ref']
        require(entry['time'] <= entry['ack'] and entry['proof']['elapsed'] > 0, 'timing')
        matching = [line for line in lease if ref+' · CPU' in line]
        require(len(matching) == 1 and entry['time'] in matching[0] and
                entry['remote']['sha256'] in matching[0], 'lease')
    repair_time = sum(k['proof']['elapsed'] for k in attempts)
    total = sum(k['proof']['elapsed'] for k in jobs) + repair_time
    require(0 < repair_time < cfg['compute']['additional_cpu_hours_max']*3600, 'repair budget')
    require(total < base.LIMIT, 'worker budget')
    if site is None:
        require(len(attempts) == 3, 'missing attempted repair')
        require(not any((base.LOCAL/n).exists() for n in
                        ('waves-intent.json','access','stage','stage-intent.json')), 'FAD started')
        # The summary descriptor requires an accepted allocation. Inspect immutable tickets directly.
        for folder in ('jobs', 'submitted'):
            require({f.name for f in (base.LOCAL/folder).iterdir()} ==
                    {base.job(k)['slug'] for k in base.RENDERS}, 'paired work started')
        require(not (base.RUN/'result.json').exists(), 'paired result on hold')
        require(not any(re.search(r'/sc203-v38-r12-(?:part|summary)', s) for s in lease), 'unplanned lease')
        try:
            selected()
        except RuntimeError as e:
            require(str(e).startswith('Unresolved target energy.'), 'unexpected stop')
        else:
            raise ValueError('No corrected data can be selected')
    else:
        for key in base.RENDERS:
            effective(key)
    return dict(version='r12', protocol_commit=original, protocol=base.PROOF,
                repair_commit=rev, repair=repair.PROOF, jobs=jobs, repairs=attempts,
                cpu_worker_wall_seconds=total, gpu_seconds=0,
                status='technical_hold' if site is None else 'technical_pass',
                accepted_attempt=None if site is None else len(attempts),
                affected_controls=cfg['roles'], affected_ids=cfg['failed_ids'],
                valid_original_rows=spec['counting']['new_audio_clips']-len(cfg['roles'])*len(cfg['failed_ids']),
                scope='Original waveform and repair receipts only. No paired estimates or selection.')


if __name__ == '__main__':
    result = audit()
    out = base.RUN/'parity.json'
    hold(out,(json.dumps(result,indent=2,allow_nan=False)+'\n').encode())
    print(result['status'], result['accepted_attempt'], result['cpu_worker_wall_seconds'], digest(out))
