"""Primary-only registration, dispatch and collection of the bounded shape check."""
import base64
import contextlib
from datetime import datetime
import io
from pathlib import Path
import subprocess
import sys
import zlib

from scripts.v37.remote import authenticate, now
from . import primary_store as store, primary_summary as transport, screen21_dispatch as parent
from . import screen_offline as offline
from .audit import require, hold
from .common import D, LOCAL as CACHE, PRIMARY, PANEL, R, ROOT, check, digest, git, read, save
from .dispatch import encode, inventory, sha

NAME='screen23'
SLUG='sc203-v38-screen23-r1'
OWNER=PRIMARY
REF=OWNER+'/'+SLUG
PROOF='20ad9477a1b837818e8ea46f54031d99a6ef45c777e9e046c6037749ee56e4ef'
RUN=R.parent/NAME
REGISTRATION=RUN/'protocol.json'
LOCAL=CACHE.parent/NAME
PIN=LOCAL/'pins.json'
TICKET=LOCAL/'intent.json'
ACK=LOCAL/'ack.json'
PKG=LOCAL/'packages'/SLUG
OUT=LOCAL/'collected'
CODE=parent.CODE+('scripts/v38/bounded_shape.py','scripts/v38/screen23_audit.py',
                  'scripts/v38/screen23_worker.py')
PLANS=parent.PLANS
MODES=['diagonal','coupled']
REVIEW=D/'SELF_REVIEW_SCREEN23_DESIGN.md'
METHOD=ROOT/'learn/v38_63_bounded_shape.md'
JOB=dict(owner=OWNER,slug=SLUG,ref=REF,datasets=[],kernels=[],gpu=False)


def dependency_files():
    files={'plans.json':encode(PLANS)}
    for path in CODE:
        files[path]=(ROOT/path).read_bytes()
        compile(files[path],path,'exec')
    return files


def definition():
    check()
    prior={k:digest(parent.RUN/(k+'.json')) for k in ('protocol','preflight','receipt','result')}
    earlier=read(parent.REGISTRATION)
    receipt=read(parent.RUN/'receipt.json')
    require(prior['preflight']==parent.PROOF==receipt['proof']['protocol'] and
            earlier['plans']==PLANS and earlier['seed']==42 and earlier['modes']==MODES
            and prior['result']==receipt['proof']['payload'] and read(parent.RUN/'result.json')['passed'],
            'screen21 technical evidence')
    hashes={k:sha(v) for k,v in dependency_files().items()}
    require(earlier['payload']=={k:hashes[k] for k in (*parent.CODE,'plans.json')},'fixture changes')
    return dict(id=NAME,stage='shape_command',split='constructed',seed=42,bands=128,limit=4.,
                plans=PLANS,modes=MODES,parent=prior,review=digest(REVIEW),derivation=digest(METHOD),
                clean_manifest=hashes['plans.json'],payload=hashes,tol=1e-10,pcm=2.**-22,
                hypothesis=('A bounded zero-sum command has a unique projection even at saturated frames. '
                            'With identical commands, the two screen21 solvers can produce distinct decoded '
                            'PCM24 samples and log-band shapes on both noise fixtures.'),
                design=('Twelve fixed screen16 inputs in order. Use screen21 mono power and triangles. '
                        'Center 10*log10(1+m/q) over all 128 bands. The surrogate target is this vector plus '
                        'the band-centered doubled triangular mean of the fixture request. Project the '
                        'difference onto the zero-sum box of +/-4 dB using 56 bisections per frame. '
                        'Apply each of the two screen21 solvers, inverse and clipped in-memory FLAC PCM24 '
                        'without level alignment. Measure shape again after decoding. No model or clean song.'),
                tests=('Five probes for flat minima, zero, one upper bound, naive drift and brentq. '
                       'Check centering against normalized band shares relative to silence. Pair sum at '
                       'the middle frame and brentq at first, middle, last. All frames for finite command, '
                       'zero sum, box, normal cone, idempotence and offset ramp from -32 to 32 dB. '
                       'Count saturated cells, overloads, changed decoded samples vs the other solver and '
                       'vs encoded input. Record mean absolute errors against synthetic target and projected '
                       'request after export for description only.'),
                decision=('Require all probes and cases. Projected peak <=4, seven command errors and '
                          'solver residual <=1e-10, gain <=4+1e-10 dB, PCM error <=2^-22. Zero request '
                          'for identity. Silence, identity and antiphase require gain <=1e-10 and matching '
                          'decodes. Both overloads must clip. Require saturation, gain separation >1e-10, '
                          'PCM difference >2^-22 and mean absolute coordinate difference >1e-10 on noise '
                          'and wide. Hold on failure. Do not choose a solver by the observed differences.'),
                scope=('Only a technical check. No recording, learned model, quality score or R3. '
                       'No inference about musical benefit or audibility.'),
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
    parents=tuple(parent.RUN/(k+'.json') for k in spec['parent'])
    support=tuple(ROOT/'scripts/v38'/f for f in ('screen_offline.py','test_screen23.py',
                     'screen21_dispatch.py','primary_store.py','primary_summary.py'))
    for p in (path,REVIEW,METHOD,Path(__file__),*parents,*support,*(ROOT/f for f in CODE)):
        rel=str(p.resolve().relative_to(ROOT))
        require(git('hash-object',str(p))==git('rev-parse',rev+':'+rel)==git('rev-parse',tip+':'+rel),
                'unpublished file '+rel)
    return rev,spec


def prepare(files,meta,rev,proof):
    require(set(files)==set(CODE)|{'binding.json','screen.json','plans.json'}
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
    from .screen23_audit import verify_result
    require(not any((RUN/n).exists() for n in ('result.json','receipt.json')),'already recorded')
    proof,data,remote=[read(OUT/k) for k in ('proof.json','result.json','remote.json')]
    require(remote==dict(ref=REF,version=1,sha256=card['sha'],private=True,gpu=False,internet=False),'remote')
    require(proof['protocol']==PROOF and proof['revision']==card['revision'] and proof['gpu'] is False
            and proof['payload']==digest(OUT/'result.json') and proof['build']==card['build']
            and proof['meta']==digest_manifest() and proof['role']==data['stage']
            and 0<proof['elapsed']<=3600,'budget or payload')
    passed=verify_result(data,read(REGISTRATION),PROOF)
    receipt=dict(protocol_commit=card['revision'],proof=proof,remote=remote,
                 acknowledged=ack['acknowledged'],lease=ticket['time'],metadata=card['metadata'],
                 gpu_seconds=0,gpu_free=ticket['quota']['available_hours'],cpu_worker_wall_seconds=proof['elapsed'])
    hold(RUN/'result.json',(OUT/'result.json').read_bytes())
    hold(RUN/'receipt.json',encode(receipt))
    print('Audited',data['stage'],len(data['cases']),passed,proof['payload'])


def digest_manifest():
    return sha(encode(PLANS))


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
        if action=='register':
            require(PROOF=='DRAFT_PENDING_REGISTRATION' and not RUN.exists() and not LOCAL.exists(),'existing run')
            save(REGISTRATION,dict(definition(),registered_vn=now()))
            print(digest(REGISTRATION))
            return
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
