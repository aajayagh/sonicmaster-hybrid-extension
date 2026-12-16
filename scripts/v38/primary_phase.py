"""R32 transport adapter. Same arithmetic, inputs, packaging and published prior checks."""
import base64
import json
import zlib
from pathlib import Path

from scripts.v37.build_recovery import stats
from . import round29, round30, round31, stage29, stage31
from .common import D, ROOT, check, digest, git, read, save
from .dispatch import encode, sha
from .eligibility import trace
from .history29 import index
from .r25_inputs import select_blobs
from .round32 import (ARMS, PROOF, TRANSFER, RUN, GROUPS, FIXED, MODULES,
                      assignment, paths, validate, control, spatial)
from .stage32 import FOLDER, INTENT, VERIFIED, combine, description


def prior_proof(study):
    from . import primary_store, primary_summary
    tag = study.RUN.name
    before = read(study.RUN/'receipts.json')
    assert before['transport'] == digest(primary_store.RECORD)
    assert before['transport_commit'] == round30.revision(primary_store.RECORD)
    _, _, ticket, ack, _ = study.paths('summary')
    card = primary_summary.packet(tag)
    accepted = primary_summary.identity(ticket, ack, card, before['transport_commit'])
    row = primary_summary.summary(tag, card, accepted)
    assert row == before['jobs'][-1]
    stage = read(primary_store.paths(tag)[2])
    assert stage == before['stage'] and stage['target'] == primary_store.plan(tag)['datasets'][1]
    assert stage['private'] and stage['collaborators'] == 0 and stage['time'] <= row['time']
    return row['proof']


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
        final=prior_proof(study)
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
        assert manifest==read(study.RUN/'receipts.json')['stage']['manifest']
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


def files_for(role,spec):
    files={'spec32.json':(RUN/'protocol.json').read_bytes()}
    if role in GROUPS:
        archive,data=spatial.anchor_package()
        assert spec['inputs']['original_files']=={k:sha(v) for k,v in archive.items()}
        files.update(archive)
        data['network']=spec['inputs']['fitboth']
    else:
        proofs={key:validate(key) for key in GROUPS}
        exported=checked()
        manifest=json.loads(exported)
        files.update(stats())
        files['plans.json']=(control.FOLDER/'r25-index.json').read_bytes()
        for k,h in spec['inputs']['r25_modules'].items():
            if k not in files:
                files[k]=(ROOT/k).read_bytes()
            assert sha(files[k])==h
        files['exports32.json']=exported
        data=dict(manifest=sha(exported),network=spec['inputs']['fitboth'],
                  render={key:v['payload'] for key,v in proofs.items()},prior=manifest['prior'],
                  fixed_exports=manifest['fixed_exports'])
        assert all(data[k]==manifest[k] for k in ('render','network'))
    for key in MODULES['render' if role in GROUPS else 'summary']:
        k='scripts/v38/'+key+'.py'
        assert k not in files
        files[k]=(ROOT/k).read_bytes()
        assert sha(files[k])==spec['inputs']['files'][k]
    return files,data


def package(role,rev,spec):
    plan=assignment(role)
    files,extra=files_for(role,spec)
    for name,raw in files.items():
        assert not Path(name).is_absolute() and '..' not in Path(name).parts
        if name.endswith('.py'):
            compile(raw,name,'exec')
    lock=dict(revision=rev,protocol=PROOF,role=role,files={k:sha(v) for k,v in files.items()},**extra)
    files['lock32.json']=encode(lock)
    packed=base64.b64encode(zlib.compress(encode({k:base64.b64encode(v).decode() for k,v in files.items()}),9))
    code=f"""import sys,json,zlib,base64,os,runpy
from pathlib import Path
base=Path('/kaggle/temp/r32')
base.mkdir(parents=True,exist_ok=False)
for name,value in json.loads(zlib.decompress(base64.b64decode({packed!r}))).items():
    p=base/name
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(base64.b64decode(value))
os.chdir(base)
sys.path.insert(0,str(base))
runpy.run_module({plan['entry']!r},run_name='__main__')
""".encode()
    compile(code,'kernel.py','exec')
    assert len(code)<900000,len(code)
    meta=dict(id=plan['ref'],title=plan['slug'],code_file='kernel.py',language='python',kernel_type='script',
              is_private=True,enable_gpu=plan['gpu'],enable_internet=False,enable_tpu=False,
              competition_sources=[],dataset_sources=plan['datasets'],kernel_sources=plan['kernels'])
    return files,meta,code,dict(job=plan,source=lock,build=sha(files['lock32.json']),sha=sha(code))
