"""Private transport of only two pinned training outputs to the Val scoring owner."""
import contextlib
import io
import json
import sys

from .build_val import R
from .pool_contract import READER, digest
from .remote import CACHE, OWNER, PRIMARY, authenticate, check, state, now
from .stage_val_pool import JOURNAL
from .seed_contract import SEEDS, validate_training
from .confirm_contract import validate_lock

NAME='sc203-v37-stability-r1'
TARGET=PRIMARY+'/'+NAME
BASE=CACHE/'replication-transfer'
FOLDER=BASE/NAME
INDEX='replication_files.json'


def read(p):
    return json.loads(p.read_bytes())


def expected():
    check()
    c=validate_lock(R)
    assert c['arm'] in ('c4_v3_learned','c4_v3_learned_gamma1')
    protocol=read(R/'protocol_A1.json')
    split=read(R.parents[1]/'clean_retrain/clean_splits.json')
    files={}
    for seed in SEEDS:
        slug=f'sc203-v37-seed{seed}-r1'
        job=read(CACHE/'receipts'/slug)
        assert job['ref']==READER+'/'+slug and job['stage']=='submitted'
        assert digest(CACHE/'packages'/slug/'kernel.py')==job['job_sha']
        p=R/f'seed{seed}/receipt.json'
        d=read(p)
        validate_training(d,seed,protocol,split)
        files[str(seed)]=dict(receipt=digest(p),checkpoint=d['checkpoint_sha256'])
    return dict(candidate=digest(R/'candidate.json'),seeds=files)


def store_once(p,payload):
    if p.exists():
        assert p.read_bytes()==payload
    else:
        check()
        with p.open('xb') as stream:
            stream.write(payload)


def retrieve():
    from .pull import get
    assert OWNER==READER
    binding=expected()
    api=authenticate(READER)
    FOLDER.mkdir(mode=0o700,parents=True,exist_ok=True)
    for seed in SEEDS:
        slug=f'sc203-v37-seed{seed}-r1'
        assert state(api,READER+'/'+slug)=='COMPLETE'
        src,=get(api,slug,r'^out/c4_v3_learned/best[.]pt$')
        assert src.stat().st_size<25_000_000
        assert digest(src)==binding['seeds'][str(seed)]['checkpoint']
        # Only transport bytes here. The model loader runs on Kaggle.
        store_once(FOLDER/f'rep_{seed}.bin',src.read_bytes())
        store_once(FOLDER/f'rep_{seed}.json',(R/f'seed{seed}/receipt.json').read_bytes())
    meta=dict(id=TARGET,title='SC203 V37 Stability R1',licenses=[{'name':'other'}],
              description='Private SC203 Stage 2 replication checkpoints and training receipts for fixed Val assessment only.')
    for filename,data in [(INDEX,binding),('dataset-metadata.json',meta)]:
        store_once(FOLDER/filename,json.dumps(data,indent=2).encode())
    print('Verified both checkpoint payloads for private transfer',digest(FOLDER/INDEX))


def package():
    assert OWNER==PRIMARY
    data=expected()
    assert read(FOLDER/INDEX)==data and read(FOLDER/'dataset-metadata.json')['id']==TARGET
    names={INDEX,'dataset-metadata.json'}
    for seed,elems in data['seeds'].items():
        for suffix,field in [('bin','checkpoint'),('json','receipt')]:
            name=f'rep_{seed}.{suffix}'
            names.add(name)
            path=FOLDER/name
            assert not path.is_symlink() and digest(path)==elems[field]
    assert names=={p.name for p in FOLDER.iterdir()}
    return dict(action='private_stage',owner=PRIMARY,dataset=NAME,private=True,
                scope='Two registered Stage 2 replicates only',manifest_sha256=digest(FOLDER/INDEX))


def upload():
    proof=package()
    api=authenticate(PRIMARY)
    assert not any(r.ref==TARGET for r in api.dataset_list(mine=True,search=NAME))
    with (BASE/'intent.json').open('x') as f:
        json.dump(proof,f)
    with JOURNAL.open('a') as f:
        print(json.dumps(dict(proof,phase='intent',time=now())),file=f)
    check()
    try:
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            reply=api.dataset_create_new(str(FOLDER),public=False,convert_to_csv=False,quiet=True)
    except Exception as exc:
        raise SystemExit('Reconcile private transfer before proceeding: '+type(exc).__name__) from None
    assert not getattr(reply,'error','')
    print('Submitted private stability transfer')


def verify():
    from kagglesdk.datasets.types.dataset_api_service import ApiGetDatasetMetadataRequest
    proof=package()
    assert read(BASE/'intent.json')==proof
    api=authenticate(OWNER)
    assert str(api.dataset_status(TARGET)).lower().rsplit('.',1)[-1]=='ready'
    request=ApiGetDatasetMetadataRequest()
    request.owner_slug,request.dataset_slug=OWNER,NAME
    with api.build_kaggle_client() as client:
        res=client.datasets.dataset_api_client.get_dataset_metadata(request)
        m=res.info
        assert not res.error_message and m.is_private and not m.collaborators
        assert m.owner_user==PRIMARY and m.dataset_slug==NAME
    actual=api.dataset_list_files(TARGET,page_size=20).files
    assert {x.name:x.total_bytes for x in actual}=={p.name:p.stat().st_size for p in FOLDER.iterdir()
        if p.name!='dataset-metadata.json'}
    proof.update(phase='verified',time=now(),dataset_id=m.dataset_id)
    with (BASE/'verified.json').open('x') as f:
        json.dump(proof,f)
    with JOURNAL.open('a') as f:
        print(json.dumps(proof),file=f)
    print('Verified private replication dataset',m.dataset_id)


if __name__=='__main__':
    dict(retrieve=retrieve,upload=upload,verify=verify)[sys.argv[1]]()
