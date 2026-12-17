"""Primary-only registration, dispatch and collection of the synthetic source-order check."""
import base64
import contextlib
from datetime import datetime
import io
from pathlib import Path
import subprocess
import sys
import zlib

from scripts.v37.remote import authenticate, now
from . import primary_store as store, primary_summary as transport, screen17_dispatch as parent
from . import screen_offline as offline
from .audit import require, hold
from scripts.v37.build_recovery import stats
from .screen22_audit import PANELS, FAULTS
from .fresh_panel36 import from_git
from .panel_join import digest as seal
from .common import D, LOCAL as CACHE, PRIMARY, PANEL, R, ROOT, check, digest, git, read, save
from .dispatch import encode, inventory, sha

NAME='screen22'
SLUG='sc203-v38-screen22-r1'
OWNER=PRIMARY
REF=OWNER+'/'+SLUG
PROOF='78fbeece541d795c29f1a2b86f775f57422c5f2f3169d2cd50b78f58e5c6cad8'
RUN=R.parent/NAME
REGISTRATION=RUN/'protocol.json'
LOCAL=CACHE.parent/NAME
PIN=LOCAL/'pins.json'
TICKET=LOCAL/'intent.json'
ACK=LOCAL/'ack.json'
PKG=LOCAL/'packages'/SLUG
OUT=LOCAL/'collected'
CODE = parent.CODE + tuple('scripts/v38/'+s+'.py' for s in
    ('fresh_panel31','fresh_panel32','fresh_panel34','fresh_panel35','fresh_panel36','sealed_outputs',
     'attribute_panel','fresh_attributes','screen22_worker')) + ('scripts/v36/summarize_scores.py','scripts/v37/paired.py')
SOURCES = ('scripts/extension/v5_plan_dev_stats.py','scripts/v37/build_recovery.py')
GENERATED = 'scripts/v37/frozen_stats.py'
REVIEW = D/'SELF_REVIEW_SCREEN22_DESIGN.md'
JOB = dict(owner=OWNER,slug=SLUG,ref=REF,datasets=[],kernels=[],gpu=False)


def dependency_files():
    plan = from_git()
    plans = {'r35':plan['r35'],'r36':plan}
    require({k:seal(v) for k,v in plans.items()}==PANELS,'plan pins')
    files = {'plans.json':encode(plans),**stats()}
    require(set(files)=={'plans.json',GENERATED},'unexpected generated file')
    for path in CODE:
        files[path]=(ROOT/path).read_bytes()
    for path,data in files.items():
        if path.endswith('.py'):
            compile(data,path,'exec')
    return files


def definition():
    check()
    hashes = {k:sha(v) for k,v in dependency_files().items()}
    parents = {}
    for tag in ('screen13','screen19'):
        folder = R.parent/tag
        refs = {k:digest(folder/(k+'.json')) for k in ('protocol','receipt','result')}
        prior = read(folder/'protocol.json')['payload']
        require(read(folder/'receipt.json')['proof']['payload']==refs['result'] and
                read(folder/'result.json')['passed'] is True,'prior check')
        for path in (set(hashes)&set(prior))-{'plans.json'}:
            require(hashes[path]==prior[path],'parent source drift')
        parents[tag] = refs
    return dict(id=NAME,stage='fresh_guard_parity',split='constructed',seed=42,draws=10000,
        panels=PANELS,parents=parents,sizes=[11,40],faults=FAULTS,tolerance=1.e-10,
        review=digest(REVIEW),payload=hashes,clean_manifest=hashes['plans.json'],
        generator={k:digest(ROOT/k) for k in SOURCES},
        purpose='Verify the same clip, source and frozen recipient in the dense and sparse tables of both '
                'registered panels even when each producer uses a different ordering.',
        design='Seven synthetic keys per source, interleaved sources, shuffled roster, independent column '
               'permutations. Use tied dummy predictors and four signed modulation values. Check all direct '
               'systems, global ranks and switches explicitly, and compare remaining policies with the '
               'canonical R29 implementation. Only after assignment generate 15 sparse tags, including '
               'zero, nine and ten observations, a threshold equality, reverb only and a singular omission.',
        oracle='For X, A0, M0, R1_matched_k0, R1_matched_k5, rise28, reverse28 and the last direct system, '
               'sum integer codes by original source. Resample totals with replacement using 10000 draws '
               'at seed 42. Recompute the ratio, every source deletion, missing denominators, eligibility '
               'and BCa 95% limits via midranks and interpolated order statistics.',
        decision='All four cases must pass. Require exact rows, endpoints, status and omission identities, '
                 'rejection of every listed fault and at most 1e-10 absolute error on finite ratios and limits. '
                 'Any failed assertion or missing case prevents technical clearance. No performance claim, '
                 'candidate selection, development recording, real weights or independent confirmation.',
        compute=dict(owners=[OWNER],ref=REF,jobs=1,cpu_hours_max=1,gpu_hours_max=0,private=True,
                     internet=False,kernel_sources=[],dataset_sources=[]))


def verify_sources(spec):
    require(spec==dict(definition(),registered_vn=spec['registered_vn']),'screen definition')


def protocol():
    check()
    path=REGISTRATION
    require(digest(path)==PROOF,'registration')
    spec=read(path)
    verify_sources(spec)
    account=read(PANEL/'outputs/account-onboarding/20261119/pool.json')['accounts'][PRIMARY]
    require(account['status']=='READY' and account['bootstrap_pass'] is True and OWNER=='maitvng','owner')
    rev=git('log','-1','--format=%H','--',str(path.relative_to(ROOT)))
    tip=git('ls-remote','origin','refs/heads/codex/v5-plan').split()[0]
    subprocess.run(['git','merge-base','--is-ancestor',rev,tip],check=True)
    for p in (path,REVIEW,Path(__file__),*(ROOT/'scripts/v38'/f for f in
              ('screen_offline.py','screen22_audit.py','test_screen22.py')),*(ROOT/f for f in (*CODE,*SOURCES))):
        rel=str(p.resolve().relative_to(ROOT))
        require(git('hash-object',str(p))==git('rev-parse',rev+':'+rel)==git('rev-parse',tip+':'+rel),
                'unpublished file '+rel)
    return rev,spec


def prepare(files,meta,rev,proof):
    require(set(files)==set(CODE)|{GENERATED,'binding.json','screen.json','plans.json'}
            and sha(files['screen.json'])==proof and read_binding(files,rev,proof),'assembly')
    expected=dict(id=REF,title=SLUG,code_file='kernel.py',language='python',kernel_type='script',
                  is_private=True,enable_gpu=False,enable_internet=False,enable_tpu=False,
                  competition_sources=[],dataset_sources=[],kernel_sources=[])
    require(meta==expected,'private CPU with no mounts')
    packed=base64.b64encode(zlib.compress(encode({k:base64.b64encode(v).decode() for k,v in files.items()}),9))
    code=f"""import sys,json,zlib,base64,os,runpy
from pathlib import Path
base=Path('/kaggle/temp/{NAME}')
base.mkdir(parents=True,exist_ok=False)
for name,value in json.loads(zlib.decompress(base64.b64decode({packed!r}))).items():
    p=base/name
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(base64.b64decode(value))
os.chdir(base)
sys.path.insert(0,str(base))
runpy.run_module('scripts.v38.{NAME}_worker',run_name='__main__')
""".encode()
    compile(code,'kernel.py','exec')
    require(len(code)<900000 and offline.unpack(code)==files,'kernel contents')
    return code


def read_binding(files,rev,proof):
    return files['binding.json']==encode(dict(protocol=proof,revision=rev,
        files={k:sha(v) for k,v in files.items() if k!='binding.json'}))


def packet(build=False):
    rev,spec=protocol()
    files,meta,_=offline.package(sys.modules[__name__],rev,spec)
    code=prepare(files,meta,rev,PROOF)
    kernel=PKG/'kernel.py'
    metadata=PKG/'kernel-metadata.json'
    if build:
        require(not any(v.exists() for v in (PKG,PIN,TICKET,ACK,OUT)),'existing attempt')
        check()
        PKG.mkdir(parents=True,mode=0o700,exist_ok=False)
        hold(kernel,code)
        save(metadata,meta)
    require(not PKG.is_symlink() and set(PKG.iterdir())=={kernel,metadata}
            and all(f.is_file() and not f.is_symlink() for f in PKG.iterdir())
            and kernel.read_bytes()==code and read(metadata)==meta,'package identity')
    card=dict(job=JOB,sha=sha(code),metadata=digest(metadata),revision=rev,build=sha(files['binding.json']))
    if build:
        save(PIN,card)
    require(read(PIN)==card,'pin mismatch')
    return card


def submit_once():
    # Called only inside the global control lock below.
    card=packet()
    for f in ('WAKE_READS','STATE','NEXT_ACTIONS','PLAN_V38','DECISIONS','LEASE','OWNERSHIP','BLOCKED_FOR_BAO'):
        (D/(f+'.md')).read_text()
    require(not any(x.exists() for x in (TICKET,ACK,OUT)) and REF not in (D/'LEASE.md').read_text(),
            'already allocated')
    api=authenticate(OWNER)
    current,live,snap=inventory(api,OWNER,folder=LOCAL)
    require(REF not in current,'existing session')
    transport.verify_unassigned(api,JOB)
    cpu,gpu=transport.capacity(api,live,snap)
    require(card['sha']==digest(PKG/'kernel.py') and card['metadata']==digest(PKG/'kernel-metadata.json'),
            'preflight hashes')
    ticket=dict(snap,ref=REF,job_sha=card['sha'],cpu_active=cpu,gpu_active=gpu,gpu=False)
    save(TICKET,ticket)
    check()
    with (D/'LEASE.md').open('a') as stream:
        stream.write(f"\n- {ticket['time']} {REF} · CPU · {cpu} CPU và {gpu} GPU kể cả hàng đợi. "
                     f"Quota API còn {ticket['quota']['available_hours']:.5f} giờ GPU. SHA-256 {card['sha']}.\n")
    check()
    with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
        reply=api.kernels_push(str(PKG))
    require(not getattr(reply,'error',''),'failed submission')
    save(ACK,dict(ticket,acknowledged=now()))
    print('Submitted once',REF,card['sha'])


def audit(card,ticket,ack):
    from .screen22_audit import verify_result
    require(not any((RUN/n).exists() for n in ('result.json','receipt.json')),'already recorded')
    proof,data,remote=[read(OUT/k) for k in ('proof.json','result.json','remote.json')]
    require(remote==dict(ref=REF,version=1,sha256=card['sha'],private=True,gpu=False,internet=False),'remote')
    require(proof['protocol']==PROOF and proof['revision']==card['revision'] and proof['gpu'] is False
            and proof['payload']==digest(OUT/'result.json') and proof['build']==card['build']
            and proof['meta']==read(REGISTRATION)['clean_manifest'] and proof['role']==data['stage']
            and 0<proof['elapsed']<=3600,'budget or payload')
    passed=verify_result(data,read(REGISTRATION),PROOF)
    receipt=dict(protocol_commit=card['revision'],proof=proof,remote=remote,
                 acknowledged=ack['acknowledged'],lease=ticket['time'],metadata=card['metadata'],
                 gpu_seconds=0,gpu_free=ticket['quota']['available_hours'],cpu_worker_wall_seconds=proof['elapsed'])
    hold(RUN/'result.json',(OUT/'result.json').read_bytes())
    hold(RUN/'receipt.json',encode(receipt))
    print('Audited',data['stage'],len(data['cases']),passed,proof['payload'])


def accepted(card):
    ticket,ack=read(TICKET),read(ACK)
    dates=[datetime.fromisoformat(v) for v in (read(REGISTRATION)['registered_vn'],
           git('log','-1','--format=%cI',card['revision']),ticket['time'],ack['acknowledged'])]
    require(ack==dict(ticket,acknowledged=ack['acknowledged']) and ticket['ref']==REF and dates==sorted(dates)
            and ticket['job_sha']==card['sha'] and ticket['owner']==PRIMARY and ticket['gpu'] is False
            and 0<=ticket['cpu_active']<5 and 0<=ticket['gpu_active']<=2 and ticket['quota']['available_hours']>=0
            and ticket['active']==ticket['cpu_active']+ticket['gpu_active'],'receipt identity')
    leases=[line for line in (D/'LEASE.md').read_text().splitlines() if REF+' · CPU' in line]
    require(len(leases)==1 and ticket['time'] in leases[0] and card['sha'] in leases[0],'lease')
    return ticket,ack


def main(action):
    check()
    with store.control():
        if action=='build':
            print('Packed',packet(True)['sha'])
            return
        if action=='submit':
            return submit_once()
        card=packet()
        ticket,ack=accepted(card)
        if action=='status':
            return transport.remote(authenticate(OWNER),card)
        if action=='collect':
            require(not OUT.exists(),'existing output')
            transport.collect(authenticate(OWNER),card,OUT)
            require(read(OUT/'proof.json')['payload']==digest(OUT/'result.json'),'output')
            print('Collected',digest(OUT/'result.json'))
            return
        if action=='audit':
            return audit(card,ticket,ack)
        raise ValueError('unknown action')


if __name__=='__main__':
    store.run(main)
