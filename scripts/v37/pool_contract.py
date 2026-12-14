"""An explicit lease allowlist. The extra account can read only the scoped Val replica."""
from pathlib import Path
import hashlib
import json

READER='hoangan269'
CODEC_READER='doanemily'
CODEC_ONLY='sc203-v37-codec0-r3'
DATASET='maitvng/sc203-v37-val560-r1'
ASSETS='aajayagh/sc203-frozen-assets-20261104'
PREFLIGHT='sc203-v37-pool-mount0-r1'
MIX='sc203-v37-mix0-r3'
ORACLE='sc203-v37-oracle0-r2'
CODEC='sc203-v37-codec0-r2'
SCORES=[f'sc203-v37-arm-score{i}-r2' for i in range(4)]
JOBS={PREFLIGHT,MIX,ORACLE,CODEC,*SCORES}
TAIL='sc203-v37-m1tail0-r1'
VAL_REPS={f'sc203-v37-seedeval{i}-r2':i for i in (1,2,11,12)}
ALL_JOBS=JOBS|{CODEC_ONLY,TAIL}|set(VAL_REPS)


def package_file(slug):
    if slug in VAL_REPS:return f'seed_evaluation_{VAL_REPS[slug]}_package.json'
    return {CODEC_ONLY:'codec_pool_package.json',TAIL:'m1_tail_package.json'}.get(slug,'val_pool_packages.json')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def mounts(slug):
    if slug in VAL_REPS:
        i=VAL_REPS[slug]
        parent=f'sc203-v37-seed{20261201+i-10}-r1' if i>10 else f'sc203-v37-seedeval{i+10}-r2'
        return dict(kernel_sources=[READER+'/'+PREFLIGHT,READER+'/'+parent],dataset_sources=[DATASET],
                    enable_gpu=i>10,enable_internet=False)
    if slug==CODEC_ONLY:
        return dict(kernel_sources=[],dataset_sources=[DATASET,ASSETS],enable_gpu=True,enable_internet=True)
    if slug not in ALL_JOBS:
        raise ValueError('Unregistered Val pool job')
    data=[DATASET]+([ASSETS] if slug==CODEC else [])
    kernels=[] if slug==PREFLIGHT else [READER+'/'+PREFLIGHT]
    if slug in SCORES or slug==TAIL:
        kernels.append(READER+'/'+MIX)
    return dict(kernel_sources=kernels,dataset_sources=data,enable_gpu=slug in (MIX,ORACLE,CODEC),
                enable_internet=slug in (PREFLIGHT,CODEC))


def validate_package(slug,meta,owner):
    if owner!=(CODEC_READER if slug==CODEC_ONLY else READER) or meta['id']!=owner+'/'+slug:
        raise ValueError('Unexpected Val pool owner')
    for name,v in mounts(slug).items():
        if meta[name]!=v:
            raise ValueError('Unexpected Val pool setting '+name)
    if not meta['is_private'] or any(meta.get(k) for k in ('enable_tpu','competition_sources','model_sources')):
        raise ValueError('Unexpected Val pool resources')


def check_assignment(slug,meta,owner,cache):
    validate_package(slug,meta,owner)
    scope='repval' if slug in VAL_REPS else 'val560'
    marker=json.loads((cache/('grant-'+scope+'-'+owner+'.json')).read_bytes())
    assert marker['action']=='grant' and marker['phase']=='verified' and marker['role']=='READER'
    assert marker['reader']==owner and marker['owner']+'/'+marker['dataset']==DATASET
    root=Path('artifacts/10_extension/v5/post_c3b/r05')
    lock=json.loads((root/package_file(slug)).read_bytes())
    folder=cache/'packages'/slug
    assert lock['jobs'][slug]['sha256']==digest(folder/'kernel.py')
    assert lock['jobs'][slug]['metadata_sha256']==digest(folder/'kernel-metadata.json')
    if slug not in (PREFLIGHT,CODEC_ONLY):
        rec=json.loads((root/'pool-mount0/pool_ready.json').read_bytes())
        assert rec['pool']['manifest_sha256']==lock['manifest_sha256']
    if slug in VAL_REPS:
        i=VAL_REPS[slug]
        assert marker['scope']=='T6.1 Val scoring only'
        assert lock['candidate']==digest(root/'candidate.json') and lock['protocol']==digest(root/'protocol_seed_execution.json')
        assert lock['trained']==digest(root/f'seed{20261201+i%10}/receipt.json')
        if i<10:assert lock['render']==digest(root/f'seedeval{i+10}/seeds_manifest.json')
    if slug in SCORES or slug==TAIL:
        assert (root/'mix0/m1_manifest.json').is_file()
    if slug==TAIL:
        assert lock['inputs']['baseline']==digest(root/'m2tail0/m2_tail.json')
        assert lock['inputs']['manifest']==digest(root/'mix0/m1_manifest.json')


def prevent_duplicate(slug,cache):
    name=slug.rsplit('-r',1)[0]
    if name not in {s.rsplit('-r',1)[0] for s in ALL_JOBS}:
        return
    for rec in (cache/'receipts').glob(name+'-r*'):
        data=json.loads(rec.read_bytes())
        owner=data['ref'].split('/')[0]
        inv=cache/('inventory.json' if owner=='maitvng' else 'inventory-'+owner+'.json')
        status=json.loads(inv.read_bytes()).get(data['ref'],[None,'UNKNOWN'])[1]
        if status not in ('ERROR','CANCELLED','CANCELED','CANCEL_ACKNOWLEDGED'):
            raise RuntimeError('Existing assignment for '+name+' on '+owner)
