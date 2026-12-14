"""Return two sets of private score files only. No weights, waveforms or raw archives."""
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

NAME='sc203-v37-stability-r2'
TARGET=PRIMARY+'/'+NAME
BASE=CACHE/'replication-scores'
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
    for i,seed in enumerate(SEEDS,1):
        slug=f'sc203-v37-seedeval{i}-r2'
        job=read(CACHE/'receipts'/slug)
        assert job['ref']==READER+'/'+slug and job['stage']=='submitted'
        assert digest(CACHE/'packages'/slug/'kernel.py')==job['job_sha']
        validate_training(read(R/f'seed{seed}/receipt.json'),seed,protocol,split)
        p=R/f'seedeval{i}/receipt.json'
        d=read(p)
        assert d['arms']==[str(seed)] and (d['clips'],d['sources'])==(560,80)
        assert d['versions']==read(R/'export0/receipt.json')['versions']
        assert d['candidate']==digest(R/'candidate.json') and d['execution']==digest(R/'protocol_seed_execution.json')
        assert d['render']==digest(R/f'seedeval{10+i}/seeds_manifest.json')
        assert set(d['scores'])=={'pq.json','spectral.json','embeddings.npz'}
        files[str(seed)]={**d['scores'],'receipt.json':digest(p)}
    return dict(candidate=digest(R/'candidate.json'),execution=digest(R/'protocol_seed_execution.json'),seeds=files)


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
    for i,seed in enumerate(SEEDS,1):
        slug=f'sc203-v37-seedeval{i}-r2'
        assert state(api,READER+'/'+slug)=='COMPLETE'
        outputs=get(api,slug,rf'^replicate_{seed}/(receipt[.]json|pq[.]json|spectral[.]json|embeddings[.]npz)$')
        expected_files=binding['seeds'][str(seed)]
        assert len(outputs)==4 and {p.name for p in outputs}==set(expected_files)
        for src in outputs:
            assert digest(src)==expected_files[src.name]
            store_once(FOLDER/(str(seed)+'_'+src.name.replace('.','_')+'.bin'),src.read_bytes())
    meta=dict(id=TARGET,title='SC203 V37 Stability R2',licenses=[{'name':'other'}],
              description='Private SC203 paired Val score receipts, spectral measurements, PQ and embeddings only.')
    for filename,data in [(INDEX,binding),('dataset-metadata.json',meta)]:
        store_once(FOLDER/filename,json.dumps(data,indent=2).encode())
    print('Verified 8 private measurement files',digest(FOLDER/INDEX))


def package():
    assert OWNER==PRIMARY
    data=expected()
    assert read(FOLDER/INDEX)==data and read(FOLDER/'dataset-metadata.json')['id']==TARGET
    names={INDEX,'dataset-metadata.json'}
    for seed,elems in data['seeds'].items():
        for key,expected_digest in elems.items():
            name=seed+'_'+key.replace('.','_')+'.bin'
            names.add(name)
            path=FOLDER/name
            assert not path.is_symlink() and digest(path)==expected_digest
    assert names=={p.name for p in FOLDER.iterdir()}
    return dict(action='private_stage',owner=PRIMARY,dataset=NAME,private=True,
                scope='Val metrics and embeddings only, no weights or audio',manifest_sha256=digest(FOLDER/INDEX))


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
