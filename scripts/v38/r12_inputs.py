"""Resolution of R12 inputs after strict between-worker checks. Keep original receipts immutable."""
from . import round12 as baseline
from . import repair12_dispatch as repair
from .common import digest, read


def checked_attempts():
    """First verified allocation only. An accepted subset is never evaluated again."""
    cfg=read(baseline.RUN/'repair.json')
    assert digest(baseline.RUN/'repair.json')==repair.PROOF and cfg['protocol']==baseline.PROOF
    attempts=[]
    for attempt in (1,2,3):
        root=repair.BASE/str(attempt)
        site=root/'collected'
        proof=read(site/'repair-proof.json')
        tech=read(site/'technical.json')
        remote=read(site/'remote.json')
        ticket=read(root/'intent.json')
        ack=read(root/'ack.json')
        pin=read(root/'pins.json')
        slug='sc203-v38-r12-parity-r'+str(attempt)
        assert proof['registration']==repair.PROOF and proof['protocol']==baseline.PROOF
        assert proof['build']==pin['build'] and proof['revision']==pin['binding']['revision']
        assert proof['technical']==digest(site/'technical.json') and proof['accepted']==tech['accepted']
        assert remote==dict(ref=baseline.PRIMARY+'/'+slug,version=1,private=True,gpu=False,internet=False,
                            sha256=pin['kernel'])
        assert ticket['ref']==remote['ref'] and ticket['job_sha']==digest(root/'packages'/slug/'kernel.py')==pin['kernel']
        assert ticket['cpu_active']<5 and ticket['gpu_active']<=2 and not ticket['gpu']
        assert all(ack[k]==v for k,v in ticket.items())
        assert (baseline.D/'LEASE.md').read_text().count(remote['ref']+' · CPU')==1
        assert set(tech['rerendered'])=={k+'/'+sid for k in cfg['roles'] for sid in cfg['failed_ids']}
        assert proof['accepted']==all(0<=v<=cfg['tolerance'] for v in tech['rerendered'].values())
        attempts.append(dict(remote=remote,time=ticket['time'],ack=ack['acknowledged'],
                             proof=proof,diagnostics=tech,metadata=pin['metadata']))
        if proof['accepted']:
            assert proof['scored']==14 and set(proof['corrected'])==set(cfg['roles'])
            assert sum(a['proof']['elapsed'] for a in attempts)<cfg['compute']['additional_cpu_hours_max']*3600
            return site,attempts
        assert proof['scored']==0 and not proof['corrected']
    return None,attempts


def selected():
    site,attempts=checked_attempts()
    if site is not None:
        return site,attempts
    raise RuntimeError('Unresolved target energy. Hold all paired comparisons.')


def effective(name):
    """Original job or corrected control, with identical roster and frozen healthy rows."""
    site,attempts=selected()
    final=attempts[-1]['proof']['corrected']
    original=baseline.check_wave(name)
    if name not in final:
        assert name in ('joint','uncertain')
        return original,baseline.collected(name)
    root=site/'corrected'/name
    payload=root/('wave12-'+name)
    entry=final[name]
    assert entry['key']==name and (entry['repaired'],entry['preserved'])==(7,553)
    assert entry['mass']==digest(root/'mass.json') and entry['exports']==digest(root/'exports.json')
    assert set(entry['payload'])==set(original['payload'])
    assert all(digest(payload/f)==h for f,h in entry['payload'].items())
    targets=read(baseline.collected('joint')/'mass.json')
    fixed=read(root/'mass.json')
    assert set(fixed)==set(targets) and len(fixed)==560
    assert all(abs(v['target']-targets[k]['target'])<=1e-6*max(targets[k]['target'],1e-20)
               and 0<=v['relative_error']<=1e-6 for k,v in fixed.items())
    ids=sorted(targets)
    assert read(payload/'pq.json')['ids']==ids==sorted(read(payload/'spectral.json'))
    return entry,payload
