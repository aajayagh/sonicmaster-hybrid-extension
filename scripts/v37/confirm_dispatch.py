"""Private pool assignment for the one registered external cohort, pinned by source and phase."""
import ast
import base64
import json
import shutil
import zlib

from .confirm_contract import PHASES, digest, read, run_name, validate_lock
from .independent_access import LEASE, REFS, ROOT_DATA, SOURCES, pin, verify_pool
from .independent_access import MEDLEY_JOB,MEDLEY_REFS,MEDLEY_LEASE,MEDLEY_SOURCES,COMMON
from .remote import CACHE, PRIMARY, CONFIRM_READER, ROOT, check
from .roster import require, registered, fingerprint

AUDIT='sc203-v37-cohortcheck-r1'
RENDER=run_name('render')
JOBS={run_name(p):p for p in PHASES}
AUDIT_FILE=ROOT_DATA/'cohortcheck0/cohortcheck.json'


def original():
    p=read(ROOT_DATA/'independent_render_package.json')
    folder=CACHE/'packages'/RENDER
    require(p['sha256']==digest(folder/'kernel.py') and p['metadata_sha256']==digest(folder/'kernel-metadata.json'),
            'Original render package changed')
    require(p['candidate']==digest(ROOT_DATA/'candidate.json') and p['inputs']==REFS,'Candidate or sources changed')
    return p


def unbundle(code):
    constants=[n.value for n in ast.walk(ast.parse(code.read_bytes())) if isinstance(n,ast.Constant) and isinstance(n.value,str)]
    packed=json.loads(zlib.decompress(base64.b64decode(max(constants,key=len))))
    return {k:base64.b64decode(v) for k,v in packed.items()}


def build_audit():
    from .package import pack
    from .remote import OWNER
    verify_pool()
    require(OWNER==PRIMARY,'Build needs the original source references')
    require(not (CACHE/'receipts'/AUDIT).exists(),'No duplicate audit')
    orig=original()
    files=unbundle(CACHE/'packages'/RENDER/'kernel.py')
    files['render_digest.json']=json.dumps({'sha256':orig['sha256']}).encode()
    files['scripts/v37/cohortcheck.py']=(ROOT/'scripts/v37/cohortcheck.py').read_bytes()
    folder=pack(AUDIT,'scripts.v37.cohortcheck',extra=files,kernels=list(SOURCES))
    receipt=dict(code=digest(folder/'kernel.py'),metadata=digest(folder/'kernel-metadata.json'),render=orig['sha256'])
    path=LEASE/'checker.json'
    if not path.exists():
        with path.open('x') as f:
            json.dump(receipt,f)
    require(read(path)==receipt,'Preflight has changed')


def verify_audit(result):
    require(result['stage']=='input_verification' and result['scored_clips']==result['evaluated_clips']==0,
            'Not an input-only preflight')
    require(result['checker']==digest(ROOT/'scripts/v37/cohortcheck.py'),'Unrecognized preflight')
    require(result['render_package']==original()['sha256'],'Different release')
    require(result['candidate']==digest(ROOT_DATA/'candidate.json'),'Different candidate')
    require(result['protocol']==digest(ROOT_DATA/'confirm_protocol.json'),'Wrong protocol')
    require(result['versions']==read(ROOT_DATA/'export0/receipt.json')['versions'],'CPU scorer version drift')
    rows=registered('independent',ROOT_DATA/'external',None)
    require(result['clips']==420 and result['sources']==60 and result['identity']==fingerprint(rows),'Invalid cohort')
    require(result['inputs']['teacher']==digest(ROOT_DATA/'teacher/receipt.json'),'Different teacher')
    require(result['inputs']['maestro']==digest(ROOT_DATA/'external/maestro_manifest.json'),'Different recordings')


def constraints(slug,metadata):
    require(slug in JOBS or slug in (AUDIT,MEDLEY_JOB),'Not an external study job')
    require(metadata['id']==PRIMARY+'/'+slug and metadata['code_file']=='kernel.py','Wrong input owner')
    require(metadata['is_private'] is True and metadata['enable_gpu']==(slug in (RENDER,MEDLEY_JOB)),'Unexpected compute')
    require(not any(metadata.get(k) for k in ['enable_internet','enable_tpu','model_sources','competition_sources','dataset_sources']),
            'Unregistered resources')
    if slug==MEDLEY_JOB:
        require(metadata['kernel_sources']==MEDLEY_REFS,'Unexpected Medley sources')
        return {**metadata,'id':CONFIRM_READER+'/'+slug}
    deps=[] if slug in [RENDER,AUDIT] else [RENDER]
    if JOBS.get(slug)=='reduce':
        deps+=[run_name(f'column{i}') for i in range(4)]
    expected=REFS+[PRIMARY+'/'+n for n in deps]
    require(len(metadata['kernel_sources'])==len(expected) and set(metadata['kernel_sources'])==set(expected),
            'Unexpected input kernels')
    return {**metadata,'id':CONFIRM_READER+'/'+slug,
            'kernel_sources':[n if n in REFS else CONFIRM_READER+'/'+n.split('/')[1] for n in metadata['kernel_sources']]}


def prepare(slug,owner,folder,meta):
    check()
    require(owner==CONFIRM_READER,'Wrong delegated account')
    verify_pool()
    if slug==MEDLEY_JOB:
        require(not (MEDLEY_LEASE/'closed.json').exists() and not list(MEDLEY_LEASE.glob('revoke-*.json')),
                'Expired Medley lease')
        proof=read(MEDLEY_LEASE/'reader.json')
        require(proof['reader']==owner and proof['can_read'] and proof['inputs']==[pin(s) for s in MEDLEY_SOURCES],
                'Medley reader not verified')
        for item in COMMON:
            require(not (LEASE/f'revoke-intent-{item}.json').exists() and read(LEASE/f'grant-{item}.json')['expected_access'],
                    'Missing shared model permission')
        cfg=constraints(slug,meta)
        pinned=read(ROOT_DATA/'medley_route.json')
        require(not list((CACHE/'receipts').glob('sc203-v37-medley-*')),'Prior Medley attempt')
        require(digest(folder/'kernel.py')==pinned['sha256'] and digest(folder/'kernel-metadata.json')==pinned['metadata_sha256'],
                'Changed Medley package')
        require(pinned['candidate']==digest(ROOT_DATA/'candidate.json'),'Medley candidate drift')
        files=unbundle(folder/'kernel.py')
        job=json.loads(files['build.json'])
        require(job['stage']=='medley' and job['candidate']==pinned['candidate'],'Invalid Medley job')
        require(job['pinned_inputs']['ordered_ids']==pinned['ordered_ids'],'Medley inputs changed')
        require(all(digest(ROOT/k)==v for k,v in job['files'].items()),'Code drift')
    else:
        require(not (LEASE/'closed.json').exists() and not list(LEASE.glob('revoke-*.json')),'Expired input lease')
        proof=read(LEASE/'reader.json')
        require(proof['reader']==owner and proof['can_read'] and proof['inputs']==[pin(s) for s in SOURCES],
                'Missing reader verification')
        for source in SOURCES:
            require(read(LEASE/f'grant-{source}.json')['expected_access'] is True,'Unverified grant')
        cfg=constraints(slug,meta)
        validate_lock(ROOT_DATA)
        if slug==AUDIT:
            pinned=read(LEASE/'checker.json')
            require(digest(folder/'kernel.py')==pinned['code'] and digest(folder/'kernel-metadata.json')==pinned['metadata'],
                    'Different preflight package')
        else:
            verify_audit(read(AUDIT_FILE))
            require(read(CACHE/'receipts'/AUDIT)['ref']==owner+'/'+AUDIT,'Wrong preflight account')
            orig=original()
            require(not (CACHE/'receipts'/slug).exists(),'Already booked')
            if slug!=RENDER:
                require(read(CACHE/'receipts'/RENDER)['ref']==owner+'/'+RENDER,'Not the render owner')
            require(orig['sha256']==digest(CACHE/'packages'/RENDER/'kernel.py'),'Different inference source')
            files=unbundle(folder/'kernel.py')
            job=json.loads(files['build.json'])
            require(job['phase']==JOBS[slug] and job['candidate']==orig['candidate'],'Stage or model drift')
            require(all(digest(ROOT/k)==v for k,v in job['files'].items()),'Packaged code drift')
    dest=CACHE/'packages'/owner/slug
    dest.mkdir(parents=True,exist_ok=True)
    for name in ('kernel.py','kernel-metadata.json'):
        p=dest/name
        if name=='kernel.py':
            if not p.exists():
                shutil.copyfile(folder/name,p)
            require(digest(p)==digest(folder/name),'Different kernel payload')
        else:
            if not p.exists():
                with p.open('x') as f:json.dump(cfg,f,indent=2)
            require(read(p)==cfg,'Refuse to replace existing metadata')
    return dest,cfg


def validate_import(slug):
    folder=CACHE/'packages'/slug
    sent=CACHE/'packages'/CONFIRM_READER/slug
    require(read(sent/'kernel-metadata.json')==constraints(slug,read(folder/'kernel-metadata.json')),'Submission drift')
    require(digest(sent/'kernel.py')==digest(folder/'kernel.py'),'Payload drift')


if __name__=='__main__':
    build_audit()
