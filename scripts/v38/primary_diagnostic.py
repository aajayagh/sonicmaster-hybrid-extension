"""R30 keeps its original bound worker and uses the primary private R25 copy."""
from datetime import datetime

from scripts.v37.remote import authenticate
from . import audit30, primary_store as store, primary_summary as transport
from . import round30 as study, screen_offline
from .audit import hold, require
from .common import PRIMARY, check, digest, git, read, save
from .dispatch import encode

FOLDER = store.LOCAL/'packages'/study.SLUG
PIN = store.LOCAL/'pins'/study.SLUG


def packet(create=False):
    # Build only the locked, unsent reference packet under the original design.
    rev,cfg = screen_offline.protocol(study)
    plan = store.plan('r30')
    if create:
        require(not any(p.exists() for p in (study.TICKET,study.ACK,study.OUT,PIN,FOLDER)),
                'already attempted')
        screen_offline.build(study)
    ref = screen_offline.audit(study)
    require(ref['binding']['revision']==rev and ref['binding']['protocol']==study.PROOF and
            ref['binding']['files']['plans.json']==cfg['clean_manifest'] and
            ref['binding']['files']['bindings.json']==digest(study.BIND), 'R30 design')
    raw = read(study.PKG/'kernel-metadata.json')
    require(raw['id']==plan['old_ref'] and raw['dataset_sources']==plan['original_datasets']
            and not raw['kernel_sources'] and raw['is_private'] and
            not any(raw[k] for k in ('enable_gpu','enable_tpu','enable_internet')), 'reference metadata')
    meta = dict(raw,id=plan['ref'],dataset_sources=plan['datasets'])
    job = dict(ref=plan['ref'],role='joint_frontier',owner=PRIMARY,slug=study.SLUG,
               datasets=plan['datasets'],kernels=[],gpu=False)
    if create:
        check()
        FOLDER.mkdir(parents=True,mode=0o700,exist_ok=False)
        with (FOLDER/'kernel.py').open('xb') as stream:
            stream.write((study.PKG/'kernel.py').read_bytes())
        save(FOLDER/'kernel-metadata.json',meta)
    require(not FOLDER.is_symlink() and all(p.is_file() and not p.is_symlink() for p in FOLDER.iterdir())
            and {p.name for p in FOLDER.iterdir()}=={'kernel.py','kernel-metadata.json'} and
            digest(FOLDER/'kernel.py')==ref['kernel'] and read(FOLDER/'kernel-metadata.json')==meta,
            'changed diagnostic')
    actual = dict(job=job,sha=ref['kernel'],source=ref['binding'],build=ref['build'],
                  metadata=digest(FOLDER/'kernel-metadata.json'),transport=digest(store.RECORD))
    if create:
        save(PIN,actual)
    require(read(PIN)==actual,'diagnostic pin')
    return actual


def final(api,card,ack,release):
    cfg = read(study.RUN/'protocol.json')
    rev = study.revision(study.RUN/'protocol.json')
    proof,data,remote = [read(study.OUT/(k+'.json')) for k in ('proof','result','remote')]
    require(remote==dict(ref=card['job']['ref'],version=1,sha256=card['sha'],private=True,
                         gpu=False,internet=False),'remote identity')
    stage = store.verified('r25',api)
    require(stage['time']<=ack['time'] and stage['manifest']==proof['meta']==cfg['clean_manifest']
            and proof['build']==card['build'] and proof['role']==data['stage']=='joint_frontier'
            and proof['protocol']==study.PROOF and proof['payload']==digest(study.OUT/'result.json')
            and not proof['gpu'] and 0<proof['elapsed']<=cfg['compute']['cpu_hours_max']*3600,'worker')
    bind = read(study.BIND)
    b_rev = study.revision(study.BIND)
    require(proof['plan']==data['plan']==digest(study.BIND) and proof['extra']==bind['extra'] and
            proof['weights']==cfg['weights']==bind['weights'] and
            rev==proof['revision']==bind['design_revision'],'binding')
    times = [datetime.fromisoformat(t) for t in (bind['registered_vn'],
             git('log','-1','--format=%cI',b_rev),ack['time'])]
    require(times==sorted(times),'binding chronology')
    audit30.verify_result(data,cfg)
    receipt = dict(protocol_commit=rev,proof=proof,remote=remote,acknowledged=ack['acknowledged'],
                   lease=ack['time'],metadata=card['metadata'],gpu_seconds=0,
                   gpu_free=ack['quota']['available_hours'],cpu_worker_wall_seconds=proof['elapsed'],
                   stage=stage,bindings_commit=b_rev,transport=digest(store.RECORD),transport_commit=release)
    hold(study.RUN/'receipt.json',encode(receipt))
    hold(study.RUN/'result.json',(study.OUT/'result.json').read_bytes())
    print('Verified diagnostic',proof['payload'])


def main(action):
    with store.control():
        revision = store.released()
        card = packet(action=='build')
        if action=='build':
            print('Original code',card['sha'])
            return
        api = authenticate(PRIMARY)
        if action=='submit':
            transport.submit_job(api,FOLDER,study.TICKET,study.ACK,study.OUT,card,'r30')
            return
        ack = transport.identity(study.TICKET,study.ACK,card,revision)
        if action=='status':
            transport.remote(api,card)
        elif action=='collect':
            transport.collect(api,card,study.OUT)
            proof = read(study.OUT/'proof.json')
            require(proof['payload']==digest(study.OUT/'result.json') and
                    proof['build']==card['build'] and proof['protocol']==study.PROOF,'collection')
            print('Collected',proof['payload'])
        elif action=='audit':
            final(api,card,ack,revision)
        else:
            raise ValueError('action')


if __name__=='__main__':
    store.run(main)
