"""Sole-owner transfer of numerical arrays, without paths, recordings, model parameters or source keys."""
import contextlib
import fcntl
import io
import json
import os
from pathlib import Path
import sys
import traceback
from scripts.v37.remote import check,authenticate,now
from .common import D,R,read,save,digest,log
from .dispatch import encode,sha
from .round31 import ARMS,PROOF,TRANSFER,REDUCER,LOCAL,validate,paths,protocol
from .r25_inputs import select_blobs
from .history29 import index
from .x_reference29 import verified_prior
from . import round30 as diagnostic
from .round31 import GROUPS

FOLDER=LOCAL/'stage'/TRANSFER.split('/')[1]
INTENT=LOCAL/'values-intent.json'
VERIFIED=LOCAL/'values-verified.json'


def frozen():
    cfg=read(R.parent/'r31/protocol.json')
    check()
    attachment=diagnostic.bound_files(remote=True)
    link=sha(attachment['bindings.json'])
    extra=json.loads(attachment['extra.json'])
    scores,files,history=verified_prior(cfg)
    assert scores['order']==extra['order']==cfg['inputs']['order']
    assert sorted(extra['means'])==cfg['control_names'][:-3]
    assert all(extra['new'][k]==v for k,v in scores['values'].items())
    scores['values']=extra['new']
    for name,point in extra['means'].items():
        if name in scores['points']:
            assert all(abs(scores['points'][name][k]-v)<=cfg['tolerances'][k] for k,v in point.items())
        else:
            scores['points'][name]=point
    assert len(scores['points'])==198 and len(scores['values'])==16
    ids=index()
    cols={}
    renders={}
    network=validate('fit')['payload']
    for role,arms in GROUPS.items():
        proof=validate(role)
        assert proof['network_sha']==network
        renders[role]=proof['payload']
        path=paths(role)[-1]
        pq=read(path/'pq.json')
        measured=read(path/'spectral.json')
        records=read(path/'diagnostics.json')
        assert ids==pq['ids']==sorted(measured)==sorted(records)
        assert set(pq['scores'])==set(arms) and all(set(row)==set(arms) for row in measured.values())
        for key in arms:
            assert key not in scores['values'] and key not in cols
            scores['values'][key]=dict(pq=pq['scores'][key],ssim=[measured[k][key]['ssim'] for k in ids],
                kl1000=[measured[k][key]['kl1000'] for k in ids],err=[measured[k][key]['guard_errors'] for k in ids])
            cols[key]=[records[i][key] for i in ids]
        files.update({k+'.bin':v for k,v in select_blobs(path/'embeddings.npz',arms).items()})
    assert set(cols)==set(ARMS)
    files['scores31.bin']=encode(scores)
    files['diagnostics31.bin']=encode(cols)
    assert len(files)==8
    for k in ('scores31.bin','diagnostics31.bin'):
        assert all(encode(q) not in files[k] for q in {*ids,*[i.rsplit('_',1)[0] for i in ids]})
    manifest=encode(dict(protocol=PROOF,history=history,render=renders,prior=link,network=network,
                         files={k:sha(v) for k,v in files.items()}))
    return files,manifest


def description():
    return dict(id=TRANSFER,title='SC203 V38 R31 Values V1',licenses=[dict(name='other')],
                description='Private anonymous measurement arrays for source-paired analysis.')


def checked():
    files,index=frozen()
    assert not FOLDER.is_symlink()
    assert {p.name for p in FOLDER.iterdir()}=={*files,'r31-index.json','dataset-metadata.json'}
    assert all(p.is_file() and not p.is_symlink() for p in FOLDER.iterdir())
    assert read(FOLDER/'dataset-metadata.json')==description()
    assert all((FOLDER/k).read_bytes()==v for k,v in files.items())
    assert (FOLDER/'r31-index.json').read_bytes()==index
    return index


def prepare():
    files,index=frozen()
    check()
    FOLDER.mkdir(mode=0o700,parents=True,exist_ok=False)
    for k,raw in {**files,'r31-index.json':index}.items():
        with (FOLDER/k).open('xb') as f:
            f.write(raw)
    save(FOLDER/'dataset-metadata.json',description())
    print('Prepared',sha(checked()))


def upload():
    index=checked()
    assert not INTENT.exists() and not VERIFIED.exists()
    api=authenticate(REDUCER)
    assert not any(r.ref==TRANSFER for r in api.dataset_list(mine=True,search=FOLDER.name))
    receipt=dict(owner=REDUCER,manifest=sha(index),target=TRANSFER,private=True,protocol=PROOF,
                 time=now(),action='private_stage',phase='intent',run_id='r31')
    save(INTENT,receipt)
    log(D/'ACCESS.jsonl',receipt)
    check()
    with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
        result=api.dataset_create_new(str(FOLDER),public=False,convert_to_csv=False,quiet=True)
    assert not getattr(result,'error','')
    print('Created once')


def verified(api,create=False):
    from kagglesdk.datasets.types.dataset_api_service import ApiGetDatasetMetadataRequest
    receipt=read(INTENT)
    assert receipt['manifest']==sha(checked()) and receipt['protocol']==PROOF and receipt['target']==TRANSFER
    assert str(api.dataset_status(TRANSFER)).rsplit('.',1)[-1].lower()=='ready'
    req=ApiGetDatasetMetadataRequest()
    req.owner_slug,req.dataset_slug=TRANSFER.split('/')
    with api.build_kaggle_client() as c:
        reply=c.datasets.dataset_api_client.get_dataset_metadata(req)
        info=reply.info
        assert not reply.error_message and info.is_private and not info.collaborators
        assert info.owner_user==REDUCER and info.dataset_slug==req.dataset_slug and info.dataset_id
        identifier=info.dataset_id
    files=api.dataset_list_files(TRANSFER,page_size=20).files
    assert len(files)==9 and {f.name:f.total_bytes for f in files}=={
        p.name:p.stat().st_size for p in FOLDER.iterdir() if p.name!='dataset-metadata.json'}
    value=dict(receipt,dataset_id=identifier,files=9,collaborators=0,phase='verified')
    if create and not VERIFIED.exists():
        entry=dict(value,time=now())
        save(VERIFIED,entry)
        log(D/'ACCESS.jsonl',entry)
    entry=read(VERIFIED)
    assert entry==dict(value,time=entry['time']) and entry['time']>=receipt['time']
    assert [json.loads(s) for s in (D/'ACCESS.jsonl').read_text().splitlines() if TRANSFER in s]==[receipt,entry]
    return entry


if __name__=='__main__':
    os.umask(0o077)
    protocol(True)
    try:
        with (LOCAL.parent/'control.lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            {'prepare':prepare,'upload':upload,'verify':lambda:verified(authenticate(REDUCER),True)}[sys.argv[1]]()
    except Exception as exc:
        print(type(exc).__name__,[(Path(f.filename).name,f.lineno)
              for f in traceback.extract_tb(exc.__traceback__)[-6:]],
              getattr(getattr(exc,'response',None),'status_code',None))
        sys.exit(1)
