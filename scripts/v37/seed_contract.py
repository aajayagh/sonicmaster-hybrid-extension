"""Verify original training scope before accepting either stability replicate."""
from hashlib import sha256
import json
import re

from .roster import require

SEEDS=(20261202,20261203)


def validate_training(record,seed,protocol,split):
    require(seed in SEEDS and record['job']==seed,'Unexpected replication seed')
    release=protocol['release']
    require(record['split_sha256']==release['split_sha256'],'Unexpected training split')
    require(record['manifest_sha256']==release['crop_manifest_sha256'],'Training audio changed')
    expected=next(info['sha256'] for info in release['checkpoints'] if info['arm']=='standalone_u')
    require(record['radar']['checkpoint_sha256']==expected,'Radar changed')
    require(record['radar']['u_deadzone_lo']==.2557595819234848 and
            record['radar']['u_deadzone_hi']==.5646280527114867,'Different deadzone')
    require(6<=record['epoch']<=20 and re.fullmatch('[a-f0-9]{64}',record['checkpoint_sha256']),'Invalid checkpoint')
    require(set(record['trainers'])=={'stage2.py'},'Unexpected training stage')
    require(record['train_seconds']>0,'Missing training time')
    for part in ['train','val']:
        ids=sorted(split[part+'_sources'])
        digest=sha256(('\n'.join(ids)+'\n').encode()).hexdigest()
        require(record['groups'][part+'_rows']==digest,'Replication source mismatch')


def allow_replication(root,cache,slug):
    from .confirm_contract import validate_lock
    candidate=validate_lock(root)
    require(candidate['arm'] in ('c4_v3_learned','c4_v3_learned_gamma1'),'Selected checkpoint is not learned')
    protocol=json.loads((root/'confirm_protocol.json').read_bytes())
    require(protocol['deployment_seed']==candidate['seed']==20261201 and protocol['replicate_seeds']==list(SEEDS),
            'Unregistered seed list')
    if slug.startswith('sc203-v37-seedeval'):
        from .pool_contract import VAL_REPS, READER
        require(slug in VAL_REPS or slug=='sc203-v37-seedeval3-r2','Retired or unknown seedeval route')
        require(not (cache/'receipts/sc203-v37-seedeval0-r1').exists(),'Other render attempt already exists')
        stage=VAL_REPS.get(slug,3)
        for seed in SEEDS if stage==3 else [20261201+stage%10]:
            t=json.loads((cache/'receipts'/f'sc203-v37-seed{seed}-r1').read_bytes())
            require(t['ref']==f'{READER}/sc203-v37-seed{seed}-r1' and t['stage']=='submitted','Training assignment drift')
            d=json.loads((root/f'seed{seed}/receipt.json').read_bytes())
            validate_training(d,seed,json.loads((root/'protocol_A1.json').read_bytes()),
                json.loads((root.parents[1]/'clean_retrain/clean_splits.json').read_bytes()))
        require(not list((cache/'receipts').glob(slug.rsplit('-r',1)[0]+'-r*')),'Evaluation stage already attempted')
        return
    if slug.startswith('sc203-v37-seed2'):
        require(slug in [f'sc203-v37-seed{i}-r1' for i in SEEDS],'Unknown training package')
        prior=list((cache/'receipts').glob(slug.rsplit('-r',1)[0]+'-r*'))
        require(not prior,'A replicate was already attempted')
        packages=json.loads((root/'parallel_packages.json').read_bytes())
        package=packages[slug.removeprefix('sc203-v37-')]
        require(sha256((cache/'packages'/slug/'kernel.py').read_bytes()).hexdigest()==package['code_sha256'],'Training package changed')


def pooled_training(slug,owner,cache,meta,root):
    """Only the two frozen Stage 2 scripts can use this private crop lease."""
    from .pool_contract import READER,PREFLIGHT
    require(owner==READER and slug in {f'sc203-v37-seed{s}-r1' for s in SEEDS},'Wrong seed destination')
    grant=json.loads((cache/('grant-seed-'+owner+'.json')).read_bytes())
    require(grant['owner']=='maitvng' and grant['reader']==owner and grant['action']=='grant' and
            grant['phase']=='verified' and grant['role']=='READER' and grant['private'] and
            grant['dataset']=='sc203-v5-c3-clean-5s' and grant['seeds']==list(SEEDS),'Seed lease not verified')
    require(meta['id']=='maitvng/'+slug and meta['kernel_sources']==['maitvng/sc203-v37-assets-r1'] and
            meta['dataset_sources']==['maitvng/sc203-v5-c3-clean-5s'] and meta['is_private'] and meta['enable_gpu']
            and not any(meta.get(k) for k in ['enable_internet','enable_tpu','model_sources','competition_sources']),
            'Unexpected seed job inputs')
    proof=json.loads((root/'pool-mount0/pool_ready.json').read_bytes())
    require(proof['protocol']==sha256((root/'protocol_A1.json').read_bytes()).hexdigest(),'Different release')
    return {**meta,'id':owner+'/'+slug,'kernel_sources':[owner+'/'+PREFLIGHT]}
