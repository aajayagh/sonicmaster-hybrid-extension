"""Register and coordinate a single owner-only, no-audio R25 diagnostic."""
import contextlib
import fcntl
import io
import json
import os
from pathlib import Path
import sys
import traceback

from scripts.v37.remote import authenticate, check, now
from . import screen_offline as offline
from .common import D, R, ROOT, digest, git, log, read, save
from .dispatch import sha
from .r25_inputs import CODE, TEMP, ROUNDS, evidence, numerical, payload as dependency_files, strip_controls

NAME='r25'
OWNER='gianghuongtruong'
SLUG='sc203-v38-r25-r1'
REF=OWNER+'/'+SLUG
STORE='sc203-v38-r25-values-v1'
DATASET=OWNER+'/'+STORE
PROOF='c2b416c6c658c187afe6793d08627a0116ba469b93c2a5ed963b6b9b0dafefcd'
RUN=R.parent/NAME
LOCAL=TEMP
PKG=LOCAL/'packages'/SLUG
OUT=LOCAL/'collected'
PIN=LOCAL/'pins.json'
TICKET=LOCAL/'intent.json'
ACK=LOCAL/'ack.json'
FOLDER=LOCAL/'stage'/STORE
INTENT=LOCAL/'values-intent.json'
VERIFIED=LOCAL/'values-verified.json'
POSITIVE=['f100k5','g100k5','h100k5','n100k5']
SRC='6eed91ee3899dbb1f2599a128f3d1cb0ffc21c74'


def requirements():
    records,hashes=evidence()
    summary=R/'c3b/summary.json'
    assert git('rev-parse',SRC+':'+str(summary.relative_to(ROOT)))==git('hash-object',str(summary))
    p,v,_=records['r20']
    from .control_roster import registry
    direct,routed,_=registry('r20')
    guards=v['guards']['M0']
    assert all(guards[k]['n']==v['guards']['A0'][k]['n'] for k in guards)
    return dict(id=NAME,run_id=NAME,stage='input_reference_sensitivity',parent=hashes,
        data=p['data'],model=p['model'],original_summary=dict(commit=SRC,sha256=digest(R/'c3b/summary.json')),
        control_names=['A0','M0','X'],alternatives=[],original_positive=POSITIVE,
        studies={name:strip_controls(records[name][0]) for name in ROUNDS},
        direct=sorted(direct|{'X'}),routed=sorted(routed),guard_order=list(guards),
        guard_support={k:[q['n'],q['sources']] for k,q in guards.items()},
        metrics=dict(absolute_gate=p['metrics']['absolute_gate'],
                     main='Lost positive source lower bounds after adding X to each historical matched control panel.',
                     secondary='Additional support, joint pass flags, lost and gained lower bounds, changes on common draws, X minus A0 and X minus M0. Higher PQ and SSIM, lower KL x 1000 and FAD are preferable.'),
        stats=dict(unit='source_id',draws=10000,seed=42,confidence=.95,
                   matching='All control pairs, linear interpolation of expectations at exactly the candidate mean PQ. Use the historical order and append X. Re-optimize in each paired draw and omission. Preserve old pairs on equal scores.',
                   support='Point defined and >=9500 defined draws. Paired percentile interval on defined draws. Missing draws count as -2 when taking the 0.025/m lower quantile with m the original candidate count per study. A pass needs support and a strictly positive bound.',
                   change='Expanded gap minus original gap on their common support only. Report undefined counts and each of the 80 recording omissions separately. Never remove a recording from the full estimate.',
                   attributes='Recompute pooled ratios per tag, with the frozen resampling of recordings represented for that tag. Use the original eligibility mask for omission sensitivity.',
                   paired='BCa contrasts on matched draws. For FAD recompute the pooled clean versus X distance before subtracting stored pooled A0 and PCM24 M0 values per draw. Include percentile interval and frozen delete-group fallback.'),
        weights=v['technical']['resamples_sha256'],
        tolerances={**p['technical']['point_tolerance'],'matched':1e-9},
        decision=dict(status='diagnostic_only',eligible=[],proposed=None),
        compute=dict(owners=[OWNER],ref=REF,gpu_hours_max=0,cpu_hours_max=1,dataset_sources=[DATASET],
                     kernel_sources=[],private=True,internet=False,jobs=1))


def verify_sources(spec):
    assert all(spec[k]==v for k,v in requirements().items())
    assert spec['clean_manifest']==spec['payload']['plans.json']
    assert spec['counting']['new_variants']==0 and spec['counting']['historical']==179
    assert spec['counting']['candidates']==37 and spec['counting']['studies']==11
    assert spec['boundary']['loss_count_at_least']==1 and spec['boundary']['reselect'] is False
    assert spec['compute']['dataset_sources']==[OWNER+'/'+STORE] and not spec['compute']['kernel_sources']


def protocol(remote=True):
    return offline.protocol(sys.modules[__name__],remote)


def audit():
    return offline.audit(sys.modules[__name__])


def describe():
    return dict(id=DATASET,title='SC203 V38 R25 Values V1',licenses=[{'name':'other'}],
                description='Private development statistics and anonymous feature arrays for SC203.')


def validate_stage():
    check()
    assert FOLDER.is_dir() and not FOLDER.is_symlink()
    idx=FOLDER/'r25-index.json'
    assert digest(idx)==read(RUN/'protocol.json')['clean_manifest']
    files=read(idx)['files']
    assert len(files)==29 and {f.name for f in FOLDER.iterdir()}=={*files,idx.name,'dataset-metadata.json'}
    assert all(f.is_file() and not f.is_symlink() for f in FOLDER.iterdir())
    assert all(k.endswith('.bin') and digest(FOLDER/k)==h for k,h in files.items())
    assert read(FOLDER/'dataset-metadata.json')==describe()
    return dict(owner=OWNER,target=DATASET,manifest=digest(idx),protocol=PROOF,private=True,
                action='private_stage',kind=NAME)


def prepare():
    _,spec=protocol()
    assert not INTENT.exists()
    files,_=numerical()
    manifest=dependency_files()['plans.json']
    assert sha(manifest)==spec['clean_manifest']
    assert {k:sha(v) for k,v in files.items()}==json.loads(manifest)['files']
    check()
    FOLDER.mkdir(mode=0o700,parents=True,exist_ok=False)
    for k,data in {**files,'r25-index.json':manifest}.items():
        assert Path(k).name==k
        with (FOLDER/k).open('xb') as f:
            f.write(data)
    save(FOLDER/'dataset-metadata.json',describe())
    print('verified local manifest',validate_stage()['manifest'])


def upload():
    protocol()
    audit()
    assert not INTENT.exists() and not VERIFIED.exists() and not TICKET.exists()
    with (LOCAL.parent/'control.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        proof=validate_stage()
        api=authenticate(OWNER)
        assert not any(row.ref==DATASET for row in api.dataset_list(mine=True,search=STORE))
        entry=dict(**proof,phase='intent',time=now())
        save(INTENT,entry)
        log(D/'ACCESS.jsonl',entry)
        check()
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            reply=api.dataset_create_new(str(FOLDER),public=False,convert_to_csv=False,quiet=True)
        assert not getattr(reply,'error','')
        print('Private stage created once')


def inspect_store(api):
    from kagglesdk.datasets.types.dataset_api_service import ApiGetDatasetMetadataRequest
    proof=validate_stage()
    intent=read(INTENT)
    assert intent==dict(**proof,phase='intent',time=intent['time'])
    assert str(api.dataset_status(DATASET)).rsplit('.',1)[-1].lower()=='ready'
    request=ApiGetDatasetMetadataRequest()
    request.owner_slug,request.dataset_slug=OWNER,STORE
    with api.build_kaggle_client() as c:
        reply=c.datasets.dataset_api_client.get_dataset_metadata(request)
        meta=reply.info
        assert not reply.error_message and meta.is_private and not meta.collaborators
        assert meta.owner_user==OWNER and meta.dataset_slug==STORE and meta.dataset_id
        identifier=meta.dataset_id
    listing=api.dataset_list_files(DATASET,page_size=100)
    assert not getattr(listing,'next_page_token',None) and len(listing.files)==30
    assert {i.name:i.total_bytes for i in listing.files}=={p.name:p.stat().st_size for p in FOLDER.iterdir()
                                                         if p.name!='dataset-metadata.json'}
    return dict(**proof,dataset_id=identifier,files=30,collaborators=0,phase='verified')


def verify():
    protocol()
    data=inspect_store(authenticate(OWNER))
    if not VERIFIED.exists():
        event=dict(**data,time=now())
        save(VERIFIED,event)
        log(D/'ACCESS.jsonl',event)
    check_record(data)
    print('Owner only, 30 files, matching manifest')


def check_record(data):
    proof=read(VERIFIED)
    assert proof==dict(**data,time=proof['time']) and read(INTENT)['time']<=proof['time']
    logs=[json.loads(line) for line in (D/'ACCESS.jsonl').read_text().splitlines() if DATASET in line]
    assert logs==[read(INTENT),proof]


def before_lease(api,current):
    from .round21 import verify_unassigned
    assert REF not in current and not TICKET.exists() and not ACK.exists()
    verify_unassigned(api,dict(ref=REF,owner=OWNER,slug=SLUG))
    check_record(inspect_store(api))


if __name__=='__main__':
    os.umask(0o077)
    actions={'prepare':prepare,'upload':upload,'verify':verify}
    if sys.argv[1] in actions:
        try:
            actions[sys.argv[1]]()
        except Exception as exc:
            print(type(exc).__name__,[(Path(f.filename).name,f.lineno)
                  for f in traceback.extract_tb(exc.__traceback__)[-6:]],
                  getattr(getattr(exc,'response',None),'status_code',None))
            sys.exit(1)
    else:
        offline.main(sys.modules[__name__])
