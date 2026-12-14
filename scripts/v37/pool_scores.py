"""Move only verified M1 measurements to the original private scoring account."""
import contextlib
import io
import json
import shutil
import sys

from .build_val import R
from .pool_contract import READER, MIX, SCORES, digest
from .remote import CACHE, PRIMARY, OWNER, authenticate, check, state, now
from .stage_val_pool import JOURNAL

NAME='sc203-v37-m1scores-r1'
TARGET=PRIMARY+'/'+NAME
BASE=CACHE/'m1-return'
FOLDER=BASE/NAME
FILES={'pq.json','spectral.json','embeddings.npz'}
INDEX='m1_score_files.json'


def read(p):
    return json.loads(p.read_bytes())


def retrieve():
    from .pull import get
    check()
    assert OWNER==READER
    api=authenticate(READER)
    m=R/'mix0/m1_manifest.json'
    assert read(CACHE/'receipts'/MIX)['ref']==READER+'/'+MIX
    assert read(m)['arms']==['r0.25','r0.5','r0.75','r1']
    bundle={'manifest':digest(m),'files':{}}
    FOLDER.mkdir(parents=True,exist_ok=True,mode=0o700)
    for i,slug in enumerate(SCORES):
        assert state(api,READER+'/'+slug)=='COMPLETE'
        rec=R/f'arm-score{i}/receipt.json'
        d=read(rec)
        assert d['manifest']==digest(m) and d['arms']==[read(m)['arms'][i]]
        assert set(d['scores'])==FILES and (d['clips'],d['sources'])==(560,80)
        assert d['versions']==read(R/'pool-mount0/pool_ready.json')['versions']
        pattern=rf'^mixscore{i}/(receipt[.]json|pq[.]json|spectral[.]json|embeddings[.]npz)$'
        paths=get(api,slug,pattern)
        assert {p.name for p in paths}==FILES|{'receipt.json'} and len(paths)==4
        for path in paths:
            expected=digest(rec) if path.name=='receipt.json' else d['scores'][path.name]
            assert digest(path)==expected
            # Preserve payloads byte for byte and prevent automatic archive conversion.
            name=f'arm{i}_'+path.name.replace('.','_')+'.bin'
            dest=FOLDER/name
            if not dest.exists():
                check()
                with path.open('rb') as src,dest.open('xb') as output:
                    shutil.copyfileobj(src,output)
            assert digest(dest)==expected
            bundle['files'][name]=dict(sha256=expected,part=i,file=path.name)
    assert len(bundle['files'])==16
    meta=dict(id=TARGET,title='SC203 V37 M1scores R1',licenses=[{'name':'other'}],
              description='Internal SC203 development measurements. Frozen M1 scores, paired source IDs and CLAP embeddings only.')
    for name,doc in [(INDEX,bundle),('dataset-metadata.json',meta)]:
        path=FOLDER/name
        if path.exists():
            assert read(path)==doc
        else:
            with path.open('x') as stream:
                json.dump(doc,stream,indent=2)
    print('Verified 4 complete M1 score receipts and payloads',digest(FOLDER/INDEX))


def package():
    check()
    assert OWNER==PRIMARY
    d=read(FOLDER/INDEX)
    assert d['manifest']==digest(R/'mix0/m1_manifest.json') and read(FOLDER/'dataset-metadata.json')['id']==TARGET
    assert len(d['files'])==16
    assert {p.name for p in FOLDER.iterdir()}==set(d['files'])|{INDEX,'dataset-metadata.json'}
    for i in range(4):
        rec=R/f'arm-score{i}/receipt.json'
        expected={**read(rec)['scores'],'receipt.json':digest(rec)}
        assert set(expected)==FILES|{'receipt.json'}
        assert {v['file']:v['sha256'] for v in d['files'].values() if v['part']==i}==expected
    for name,m in d['files'].items():
        assert digest(FOLDER/name)==m['sha256']
    return dict(action='private_stage',dataset=NAME,owner=PRIMARY,manifest_sha256=digest(FOLDER/INDEX),
                private=True,scope='M1 receipts, scores and embeddings only')


def upload():
    proof=package()
    api=authenticate(PRIMARY)
    assert not any(item.ref==TARGET for item in api.dataset_list(mine=True,search=NAME))
    with (BASE/'intent.json').open('x') as stream:
        json.dump(proof,stream)
    with JOURNAL.open('a') as stream:
        print(json.dumps(dict(proof,phase='intent',time=now())),file=stream)
    check()
    try:
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            reply=api.dataset_create_new(str(FOLDER),public=False,quiet=True,convert_to_csv=False)
    except Exception as exc:
        raise SystemExit('Score staging '+type(exc).__name__+' — reconcile before proceeding') from None
    if getattr(reply,'error',''):
        raise RuntimeError('Score staging request rejected')
    print('Submitted private M1 results')


def verify():
    from kagglesdk.datasets.types.dataset_api_service import ApiGetDatasetMetadataRequest
    proof=package()
    assert proof==read(BASE/'intent.json')
    api=authenticate(PRIMARY)
    assert str(api.dataset_status(TARGET)).lower().rsplit('.',1)[-1]=='ready'
    req=ApiGetDatasetMetadataRequest()
    req.owner_slug,req.dataset_slug=PRIMARY,NAME
    with api.build_kaggle_client() as client:
        response=client.datasets.dataset_api_client.get_dataset_metadata(req)
        meta=response.info
        assert not response.error_message and meta.is_private and not meta.collaborators
        assert meta.dataset_slug==NAME and meta.owner_user==PRIMARY
    files=api.dataset_list_files(TARGET,page_size=100).files
    assert {item.name:item.total_bytes for item in files}=={
        p.name:p.stat().st_size for p in FOLDER.iterdir() if p.name!='dataset-metadata.json'}
    proof.update(dataset_id=meta.dataset_id,phase='verified',time=now())
    with (BASE/'verified.json').open('x') as stream:
        json.dump(proof,stream)
    with JOURNAL.open('a') as stream:
        print(json.dumps(proof),file=stream)
    print('Verified private M1 staging',meta.dataset_id)


if __name__=='__main__':
    dict(retrieve=retrieve,upload=upload,verify=verify)[sys.argv[1]]()
