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
from .round32 import ARMS,PROOF,TRANSFER,REDUCER,LOCAL,validate,paths,protocol
from .r25_inputs import select_blobs
from .history29 import index
from .round32 import GROUPS, FIXED, RUN
from . import round29, round30, round31, stage29, stage31
from .common import git
from .eligibility import trace


FOLDER=LOCAL/'stage'/TRANSFER.split('/')[1]
INTENT=LOCAL/'values-intent.json'
VERIFIED=LOCAL/'values-verified.json'


def ready(cfg):
    check()
    tip=git('ls-remote','origin','refs/heads/codex/v5-plan').split()[0]
    bindings={}
    for study in (round29,round31):
        root=study.RUN
        tag=root.name
        item={k:round30.committed(root/(k+'.json'),tip) for k in ('protocol','result','receipts')}
        item['review']=round30.committed(D/('SELF_REVIEW_'+tag.upper()+'.md'),tip)
        assert item['protocol']==study.PROOF==cfg['parent'][tag]['protocol']
        receipt=read(root/'receipts.json')
        final=study.validate('summary')
        assert receipt['protocol']==final['protocol']==study.PROOF
        assert receipt['jobs'][-1]['proof']==final and final['payload']==item['result']
        assert final['weights']==cfg['weights']
        trace(tag)
        bindings[tag]=item
    return bindings


def previous(cfg):
    bindings=ready(cfg)
    # Prior committed results contain means, the private packets retain per-clip rows.
    for study,stage in ((round29,stage29),(round31,stage31)):
        key=study.RUN.name
        manifest=sha(stage.checked())
        assert manifest==read(stage.VERIFIED)['manifest']
        assert read(study.RUN/'result.json')['technical']['manifest']==manifest
        bindings[key]['manifest']=manifest
    data=read(stage31.FOLDER/'scores31.bin')
    measured=read(stage29.FOLDER/'scores29.bin')
    old=read(round31.RUN/'result.json')
    fixed=read(round29.RUN/'result.json')
    assert data['order']==measured['order']==cfg['inputs']['order']
    assert set(old['systems'])==set(cfg['control_names'][:-2])
    assert len(data['points'])==198 and len(data['values'])==20
    for name,point in old['systems'].items():
        if name in data['points']:
            assert all(abs(data['points'][name][k]-point[k])<=cfg['tolerances'][k] for k in ('pq','ssim'))
        else:
            assert name in round31.ARMS
            data['points'][name]={k:point[k] for k in ('pq','ssim')}
    row=measured['values'][FIXED]
    assert all(data['values'][FIXED][k]==row[k] for k in ('pq','ssim'))
    assert all(abs(data['points'][FIXED][k]-fixed['systems'][FIXED][k])<=cfg['tolerances'][k]
               for k in ('pq','ssim'))
    data['values'][FIXED]=row
    data['points'][FIXED]=fixed['systems'][FIXED]
    data['guards'][FIXED]={k:v['guard'] for k,v in fixed['guards'][FIXED].items()}
    exports=read(round29.paths('render')[-1]/'exports.json')
    baseline={i:v[FIXED] for i,v in exports.items()}
    files={name+'.bin':(stage29.FOLDER/(name+'.bin')).read_bytes()
           for name in ('b100k5','h100k5',FIXED)}
    return data,files,baseline,bindings


def combine(ids,baseline,parts):
    # Do not use one role to patch holes in the other. Check each fixed control separately.
    assert sorted(baseline)==ids and set(parts)==set(GROUPS)
    cols={}
    for role,arms in GROUPS.items():
        exported,records=parts[role]
        assert sorted(exported)==ids==sorted(records)
        assert all(set(x)=={FIXED,*arms} for x in (*exported.values(),*records.values()))
        assert all(exported[i][FIXED]==baseline[i] for i in ids)
        fixed=[records[i][FIXED] for i in ids]
        if FIXED in cols:
            for a,b in zip(cols[FIXED],fixed,strict=True):
                assert set(a)==set(b) and a['clipped']==b['clipped'] and a['zero_weight']==b['zero_weight']
                assert all(abs(a[k]-b[k])<=1e-6 for k in a)
        else:
            cols[FIXED]=fixed
        for arm in arms:
            assert arm not in cols
            cols[arm]=[records[i][arm] for i in ids]
    assert set(cols)=={FIXED,*ARMS}
    return cols


def frozen():
    check()
    cfg=read(RUN/'protocol.json')
    scores,files,baseline,bindings=previous(cfg)
    ids=index()
    assert sha(encode(ids))==cfg['inputs']['order']
    renders={}
    parts={}
    for role in GROUPS:
        proof=validate(role)
        assert proof['network_sha']==cfg['inputs']['fitboth']
        renders[role]=proof['payload']
        path=paths(role)[-1]
        parts[role]=(read(path/'exports.json'),read(path/'diagnostics.json'))
    cols=combine(ids,baseline,parts)
    for role,arms in GROUPS.items():
        path=paths(role)[-1]
        pq=read(path/'pq.json')
        measured=read(path/'spectral.json')
        assert ids==pq['ids']==sorted(measured)
        assert set(pq['scores'])==set(arms) and all(set(row)==set(arms) for row in measured.values())
        for key in arms:
            assert key not in scores['values']
            scores['values'][key]=dict(pq=pq['scores'][key],ssim=[measured[k][key]['ssim'] for k in ids],
                kl1000=[measured[k][key]['kl1000'] for k in ids],err=[measured[k][key]['guard_errors'] for k in ids])
        files.update({k+'.bin':v for k,v in select_blobs(path/'embeddings.npz',arms).items()})
    files['scores32.bin']=encode(scores)
    files['diagnostics32.bin']=encode(cols)
    assert len(files)==8 and len(scores['values'])==23 and len(scores['points'])==202
    for k in ('scores32.bin','diagnostics32.bin'):
        assert all(encode(q) not in files[k] for q in {*ids,*[i.rsplit('_',1)[0] for i in ids]})
    manifest=encode(dict(protocol=PROOF,history=cfg['inputs']['history'],render=renders,prior=bindings,
                         network=cfg['inputs']['fitboth'],fixed_exports=sha(encode(baseline)),
                         files={k:sha(v) for k,v in files.items()}))
    return files,manifest


def description():
    return dict(id=TRANSFER,title='SC203 V38 R32 Values V1',licenses=[dict(name='other')],
                description='Private anonymous measurement arrays for source-paired analysis.')


def checked():
    files,index=frozen()
    assert not FOLDER.is_symlink()
    assert {p.name for p in FOLDER.iterdir()}=={*files,'r32-index.json','dataset-metadata.json'}
    assert all(p.is_file() and not p.is_symlink() for p in FOLDER.iterdir())
    assert read(FOLDER/'dataset-metadata.json')==description()
    assert all((FOLDER/k).read_bytes()==v for k,v in files.items())
    assert (FOLDER/'r32-index.json').read_bytes()==index
    return index


def prepare():
    files,index=frozen()
    check()
    FOLDER.mkdir(mode=0o700,parents=True,exist_ok=False)
    for k,raw in {**files,'r32-index.json':index}.items():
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
                 time=now(),action='private_stage',phase='intent',run_id='r32')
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
