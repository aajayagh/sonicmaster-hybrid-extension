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
from .round29 import ARMS,PROOF,TRANSFER,REDUCER,LOCAL,validate,paths,protocol
from .r25_inputs import select_blobs
from .history29 import BASE,index
from .x_reference29 import verified_prior

FOLDER=LOCAL/'stage'/TRANSFER.split('/')[1]
INTENT=LOCAL/'values-intent.json'
VERIFIED=LOCAL/'values-verified.json'


def frozen():
    proof=validate('render')
    cfg=read(R.parent/'r29/protocol.json')
    scores,files,history=verified_prior(cfg)
    path=paths('render')[-1]
    pq=read(path/'pq.json')
    measured=read(path/'spectral.json')
    spatial=read(path/'spatial.json')
    ids=index()
    assert ids==pq['ids']==sorted(measured)==sorted(spatial)
    assert set(pq['scores'])==set(ARMS) and all(set(row)==set(ARMS) for row in measured.values())
    for key in ARMS:
        scores['values'][key]=dict(pq=pq['scores'][key],ssim=[measured[k][key]['ssim'] for k in ids],
            kl1000=[measured[k][key]['kl1000'] for k in ids],err=[measured[k][key]['guard_errors'] for k in ids])
    cols={}
    for arm in (BASE,*ARMS):
        fields={'width','covariance'}
        if arm!=BASE:
            fields.update(('power','before','peak_db','clipped','drift'))
        if arm=='project29':
            fields.add('retained')
        assert all(set(spatial[i][arm])==fields for i in ids)
        cols[arm]={k:[spatial[i][arm][k] for i in ids] for k in sorted(fields)}
    files.update({k+'.bin':v for k,v in select_blobs(path/'embeddings.npz',ARMS).items()})
    files['scores29.bin']=encode(scores)
    files['spatial29.bin']=encode(cols)
    assert len(files)==7
    for k in ('scores29.bin','spatial29.bin'):
        assert all(encode(q) not in files[k] for q in {*ids,*[i.rsplit('_',1)[0] for i in ids]})
    manifest=encode(dict(protocol=PROOF,history=history,render=proof['payload'],
                         files={k:sha(v) for k,v in files.items()}))
    return files,manifest


def description():
    return dict(id=TRANSFER,title='SC203 V38 R29 Values V1',licenses=[dict(name='other')],
                description='Private anonymous measurement arrays for source-paired analysis.')


def checked():
    files,index=frozen()
    assert not FOLDER.is_symlink()
    assert {p.name for p in FOLDER.iterdir()}=={*files,'r29-index.json','dataset-metadata.json'}
    assert all(p.is_file() and not p.is_symlink() for p in FOLDER.iterdir())
    assert read(FOLDER/'dataset-metadata.json')==description()
    assert all((FOLDER/k).read_bytes()==v for k,v in files.items())
    assert (FOLDER/'r29-index.json').read_bytes()==index
    return index


def prepare():
    files,index=frozen()
    check()
    FOLDER.mkdir(mode=0o700,parents=True,exist_ok=False)
    for k,raw in {**files,'r29-index.json':index}.items():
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
                 time=now(),action='private_stage',phase='intent',run_id='r29')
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
    assert len(files)==8 and {f.name:f.total_bytes for f in files}=={
        p.name:p.stat().st_size for p in FOLDER.iterdir() if p.name!='dataset-metadata.json'}
    value=dict(receipt,dataset_id=identifier,files=8,collaborators=0,phase='verified')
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
