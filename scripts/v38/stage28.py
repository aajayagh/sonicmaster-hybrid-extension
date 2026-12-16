"""Repackage verified R16 numerical evidence for the owner of the R25 panel. Never read audio."""
import contextlib
import fcntl
import io
import json
import os
from pathlib import Path
import sys
import traceback
import requests
from scripts.v37.remote import check,authenticate,now
from .common import D,R,read,save,digest,log
from .dispatch import encode,sha
from .r25_inputs import select_blobs
from . import round25 as archive

LIBRARY=R.parent/'r16'
SOURCE=archive.LOCAL.parent/'r16/collected'
LOCAL=archive.LOCAL.parent/'r28'
OWNER=archive.OWNER
STORAGE=OWNER+'/sc203-v38-r28-values-v1'
FOLDER=LOCAL/'stage'/STORAGE.split('/')[1]
INTENT=LOCAL/'values-intent.json'
VERIFIED=LOCAL/'values-verified.json'
FIXED=('n100k5','h100k5')


def frozen():
    check()
    base=read(LIBRARY/'receipts.json')
    history=read(archive.FOLDER/'r25-index.json')['provenance']
    assert history['rounds']['r16']['receipts']==digest(LIBRARY/'receipts.json')
    assert history['rounds']['r16']['protocol']==base['protocol']==digest(LIBRARY/'protocol.json')
    assert history['rounds']['r16']['result']==digest(LIBRARY/'result.json')
    ids=read(R/'c3b/pq.json')['ids']
    assert sorted(set(ids))==ids and len(ids)==560 and sha(encode(ids))==history['source_order']
    def verify(key):
        proof=read(SOURCE/key/'proof.json')
        assert proof['role']==key and proof['protocol']==base['protocol']
        assert sum(job['proof']==proof for job in base['jobs'])==1
        return proof
    files={}
    props={}
    parts=[]
    hashes={}
    for name in FIXED:
        p=verify(name)
        where=SOURCE/name
        assert all(digest(where/key)==value for key,value in p['payload'].items())
        assert p['exports']==digest(where/'exports.json') and p['predictor']=='fitboth'
        sp=read(where/'spectral.json')
        pq=read(where/'pq.json')
        assert sorted(sp)==ids==pq['ids'] and all(set(v)=={name} for v in sp.values())
        assert all(p['payload'][file]==h for file,h in history['score_files'][name].items())
        props[name]=dict(kl1000=[sp[k][name]['kl1000'] for k in ids],
                         err=[sp[k][name]['guard_errors'] for k in ids])
        members=select_blobs(where/'embeddings.npz',('ids',name))
        raw=members['ids']
        # Check only the UTF-32 source roster, never decode the embedding on the coordinator.
        assert raw[:8]==b'\x93NUMPY\x01\x00' and b"'descr': '<U12'" in raw[:120]
        offset=10+int.from_bytes(raw[8:10],'little')
        assert raw[offset:]==b''.join(s.ljust(12,'\0').encode('utf-32-le') for s in ids)
        assert p['network_sha']==base['networks']['fitboth']
        files[name+'.bin']=members[name]
        hashes[name]=dict(payload=p['payload'],network=p['network_sha'],exports=p['exports'])
    assert hashes[FIXED[0]]['network']==hashes[FIXED[1]]['network']
    weights=read(archive.RUN/'protocol.json')['weights']
    for index in range(8):
        proof=verify(f'part{index}')
        packet=SOURCE/f'part{index}/draws.bin'
        assert proof['index']==index and proof['payload']==digest(packet) and proof['weights']==weights
        parts.append(proof['payload'])
        for tag,data in select_blobs(packet,('indices',*FIXED)).items():
            files[f'part{index}-{tag}.bin']=data
    files['rows28.bin']=encode(props)
    assert not any(encode(sid) in files['rows28.bin'] for sid in ids)
    meta=dict(files={k:sha(v) for k,v in files.items()},parents=hashes,parts=parts,
              order=history['source_order'],weights=weights,protocol16=base['protocol'])
    assert len(files)==27
    return files,encode(meta)


def description():
    return dict(id=STORAGE,title='SC203 V38 R28 Values V1',licenses=[dict(name='other')],
                description='Private anonymous arrays to evaluate paired policy decisions.')


def checked():
    files,index=frozen()
    assert not FOLDER.is_symlink()
    assert {p.name for p in FOLDER.iterdir()}=={*files,'r28-index.json','dataset-metadata.json'}
    assert all(p.is_file() and not p.is_symlink() for p in FOLDER.iterdir())
    assert read(FOLDER/'dataset-metadata.json')==description()
    assert all((FOLDER/k).read_bytes()==v for k,v in files.items())
    assert (FOLDER/'r28-index.json').read_bytes()==index
    return index


def prepare():
    from .round28 import protocol
    _,spec=protocol(True)
    files,index=frozen()
    assert sha(index)==spec['extra_manifest'] and not any(p.exists() for p in (FOLDER,INTENT,VERIFIED))
    check()
    FOLDER.mkdir(mode=0o700,parents=True,exist_ok=False)
    for name,blob in {**files,'r28-index.json':index}.items():
        check()
        with (FOLDER/name).open('xb') as f:
            f.write(blob)
    save(FOLDER/'dataset-metadata.json',description())
    print('Prepared',sha(checked()))


def upload():
    from .round28 import PROOF,protocol
    _,spec=protocol(True)
    index=checked()
    assert sha(index)==spec['extra_manifest'] and not INTENT.exists() and not VERIFIED.exists()
    api=authenticate(OWNER)
    assert not any(r.ref==STORAGE for r in api.dataset_list(mine=True,search=FOLDER.name))
    try:
        api.dataset_list_files(STORAGE,page_size=1)
    except requests.HTTPError as e:
        assert e.response.status_code in (403,404)
    else:
        raise RuntimeError('Existing data store')
    event=dict(owner=OWNER,manifest=sha(index),target=STORAGE,private=True,protocol=PROOF,
               time=now(),action='private_stage',phase='intent',run_id='r28')
    save(INTENT,event)
    log(D/'ACCESS.jsonl',event)
    check()
    with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
        result=api.dataset_create_new(str(FOLDER),public=False,convert_to_csv=False,quiet=True)
    assert not getattr(result,'error','')
    print('Created once')


def verified(api,create=False):
    from .round28 import PROOF
    from kagglesdk.datasets.types.dataset_api_service import ApiGetDatasetMetadataRequest
    receipt=read(INTENT)
    assert receipt['manifest']==sha(checked()) and receipt['protocol']==PROOF and receipt['target']==STORAGE
    assert str(api.dataset_status(STORAGE)).rsplit('.',1)[-1].lower()=='ready'
    req=ApiGetDatasetMetadataRequest()
    req.owner_slug,req.dataset_slug=STORAGE.split('/')
    with api.build_kaggle_client() as c:
        reply=c.datasets.dataset_api_client.get_dataset_metadata(req)
        info=reply.info
        assert not reply.error_message and info.is_private and not info.collaborators
        assert info.owner_user==OWNER and info.dataset_slug==req.dataset_slug and info.dataset_id
        identifier=info.dataset_id
    listing=api.dataset_list_files(STORAGE,page_size=100)
    assert not getattr(listing,'next_page_token',None) and len(listing.files)==28
    assert {f.name:f.total_bytes for f in listing.files}=={
        p.name:p.stat().st_size for p in FOLDER.iterdir() if p.name!='dataset-metadata.json'}
    value=dict(receipt,dataset_id=identifier,files=28,collaborators=0,phase='verified')
    if create and not VERIFIED.exists():
        entry=dict(value,time=now())
        save(VERIFIED,entry)
        log(D/'ACCESS.jsonl',entry)
    entry=read(VERIFIED)
    assert entry==dict(value,time=entry['time']) and entry['time']>=receipt['time']
    assert [json.loads(s) for s in (D/'ACCESS.jsonl').read_text().splitlines() if STORAGE in s]==[receipt,entry]
    return entry


if __name__=='__main__':
    from .round28 import protocol
    os.umask(0o077)
    try:
        protocol(True)
        with (LOCAL.parent/'control.lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            {'prepare':prepare,'upload':upload,'verify':lambda:verified(authenticate(OWNER),True)}[sys.argv[1]]()
    except Exception as exc:
        print(type(exc).__name__,[(Path(f.filename).name,f.lineno)
              for f in traceback.extract_tb(exc.__traceback__)[-6:]],
              getattr(getattr(exc,'response',None),'status_code',None))
        sys.exit(1)
