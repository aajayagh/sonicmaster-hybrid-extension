"""Validate the other registered round before counting its live CPU work."""
from .common import digest, read
from .round07 import verify_remote
from scripts.v37.remote import PRIMARY, check


def concurrent_cpu(api, ref, other):
    check()
    if other=='r26':
        from . import round26 as r
        from .service21 import receipt,remote,registered
        spec=r.assignment('render')
        bound=receipt()
        if ref!=spec['ref'] or bound['ref']!=ref:
            raise ValueError('Unexpected waveform session')
        assert remote(api,spec,bound['sha256'])==registered(spec)
        return other
    if other=='screen06':
        from . import screen06_dispatch as m
        if ref!=m.REF or m.OWNER!=PRIMARY:
            raise ValueError('Unexpected spectral check')
        ticket,ack=read(m.TICKET),read(m.ACK)
        assert all(ack[k]==v for k,v in ticket.items())
        assert ticket['ref']==ref and ticket['owner']==PRIMARY and not ticket['gpu']
        pin=m.audit()
        assert ticket['job_sha']==pin['kernel'] and pin['binding']['protocol']==m.PROOF
        bound=verify_remote(api,ref,pin['kernel'],cpu=True)
        assert bound==dict(ref=ref,version=1,sha256=pin['kernel'],private=True,gpu=False,internet=False)
        return other
    if other=='r16':
        from . import round16 as m
        allowed=(*m.RENDERS,'summary')
    elif other=='r17':
        from . import round17 as m
        allowed=(*m.RENDERS,'summary')
    elif other=='r18':
        from . import round18 as m
        allowed=(*m.RENDERS,'summary')
    elif other=='r20':
        from . import round20 as m
        allowed=(*m.RENDERS,'summary')
    elif other=='r21':
        from . import round21 as m
        allowed=m.RENDERS
    elif other=='r15':
        from . import round15 as m
        allowed=(*m.RENDERS,'summary')
    else:
        raise ValueError('Unexpected concurrent round')
    choices=[k for k in allowed if m.job(k)['ref']==ref]
    if len(choices)!=1:
        raise ValueError('Unexpected concurrent role')
    key=choices[0]
    plan=m.job(key)
    ticket=read(m.receipt(key))
    if m.recovered(key).exists():
        prior=read(m.LOCAL/'rate-limited'/plan['slug'])
        assert prior['http']==429 and prior['job_sha']==ticket['job_sha']
        ticket=read(m.recovered(key))
    ack=read(m.LOCAL/'submitted'/plan['slug'])
    assert all(ack[k]==v for k,v in ticket.items())
    assert ticket['ref']==plan['ref']==ref and ticket['owner']==plan['owner']==PRIMARY
    assert not ticket['gpu'] and not plan['gpu']
    pin=m.audit(key)
    assert ticket['job_sha']==pin['sha'] and pin['source']['protocol']==m.PROOF==digest(m.RUN/'protocol.json')
    bound=verify_remote(api,ref,pin['sha'],cpu=True)
    assert bound==dict(ref=ref,version=1,sha256=pin['sha'],private=True,gpu=False,internet=False)
    return key


def activation_gpu(api,ref):
    from . import screen04_dispatch as m
    check()
    assert ref==m.REF and m.OWNER==PRIMARY
    ticket=read(m.TICKET)
    ack=read(m.ACK)
    assert all(ack[k]==v for k,v in ticket.items()) and ticket['gpu']
    assert ticket['ref']==ref and ticket['owner']==PRIMARY
    pin=m.audit()
    assert ticket['job_sha']==pin['kernel'] and pin['binding']['protocol']==m.PROOF
    remote=verify_remote(api,ref,pin['kernel'],cpu=False)
    assert remote==dict(ref=ref,version=1,sha256=pin['kernel'],private=True,gpu=True,internet=False)
