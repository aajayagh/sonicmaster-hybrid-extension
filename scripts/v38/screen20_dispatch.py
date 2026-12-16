"""Single private CPU screen using only the synthetic fixtures of screen16."""
import contextlib
import io
from pathlib import Path
import sys

from scripts.v37.remote import authenticate, now
from . import primary_store as store, primary_summary as transport, screen16_dispatch as parent
from . import screen_offline as offline
from .audit import require
from .common import D, LOCAL as CACHE, PRIMARY, R, ROOT, check, digest, git, read, save
from .dispatch import encode, inventory, sha

NAME = 'screen20'
SLUG = 'sc203-v38-screen20-r1'
OWNER = PRIMARY
REF = OWNER+'/'+SLUG
PROOF = '632b1985ef04ce2e06c245772ca5617a03c07aed770b61330b9a0f53c3d16685'
RUN = R.parent/NAME
LOCAL = CACHE.parent/NAME
PIN = LOCAL/'pins.json'
TICKET = LOCAL/'intent.json'
ACK = LOCAL/'ack.json'
PKG = LOCAL/'packages'/SLUG
OUT = LOCAL/'collected'
CODE = parent.CODE+('scripts/v38/lapped_stereo.py','scripts/v38/screen20_worker.py')
PLANS = parent.PLANS
MODES = ['energy','direct','lapped']
REVIEW = D/'SELF_REVIEW_SCREEN20_DESIGN.md'
METHOD = ROOT/'learn/v38_49_local_stereo.md'
JOB = dict(owner=OWNER,slug=SLUG,ref=REF,datasets=[],kernels=[],gpu=False)


def dependency_files():
    files = {'plans.json':encode(PLANS)}
    for path in CODE:
        files[path]=(ROOT/path).read_bytes()
        compile(files[path],path,'exec')
    return files


def definition():
    check()
    prior = {k:digest(parent.RUN/(k+'.json')) for k in ('protocol','result','receipt')}
    earlier = read(parent.RUN/'protocol.json')
    receipt = read(parent.RUN/'receipt.json')
    require(prior['protocol']==parent.PROOF and earlier['plans']==PLANS and earlier['seed']==42
            and prior['result']==receipt['proof']['payload'] and read(parent.RUN/'result.json')['passed'],
            'synthetic predecessor')
    hashes = {k:sha(v) for k,v in dependency_files().items()}
    require(earlier['payload']=={k:hashes[k] for k in (*parent.CODE,'plans.json')}, 'fixture changes')
    return dict(id=NAME,stage='lapped_stereo',split='constructed',seed=42,block=512,
                plans=PLANS,modes=MODES,parent=prior,review=digest(REVIEW),derivation=digest(METHOD),
                clean_manifest=hashes['plans.json'],payload=hashes,pre=1e-6,wave=1e-5,pcm=2.**-22,
                hypothesis='An orthogonal rotation at block boundaries permits exact inversion and global stereo Gram preservation before export. Local Gram preservation is tested after reapplying the same analysis. Neither claim extends to PCM export or to the energy-only control.',
                design='Apply the screen16 free proposal to each fixture. Use one 512 sample hop. Merge the remainder into the last complete block. Pair reflected adjacent half-blocks with linearly decreasing rotation from pi/4 to zero at half-sample centers. Compare scalar energy matching in rotated blocks, matrix matching without rotation and matrix matching with rotation. No clipping or level change before the inverse. Simulate PCM24 FLAC in memory only.',
                tests='Five probes for polar orientation, silence, unavailable target, mono and deficient cross-moment. For each mode verify the best inner product by the scalar energy bound or the two-dimensional trace and determinant formula. For Gram modes use source rank cutoff 1e-12 of its largest singular value. If a required singular value of T B^T does not exceed 1e-12 times source and target norms, retain the input, count and exempt that block from the objective. Also retain the input for a silent target. Use denominator floors of 1e-10 times mean source block energy floored at 1e-24, and 1e-24 for global energy.',
                decision='Require five probes and all 36 cells. Inversion, objective and block energy at most 1e-6. Local and global Gram errors at most 1e-6 except scalar energy mode. Swap and identity errors at most 1e-5. PCM error at most 2^-22 relative to clipped float32. No movement on silence. Every overload must clip. For noise and wide require movement above 1e-5 and no fallback. Record deviations after export, no ranking. Hold this mechanism if any check fails.',
                scope='Constructed signal tests only. No data sources, scores, candidate, training, confirmation, change to R32 or use of either closed split.',
                compute=dict(owners=[OWNER],ref=REF,jobs=1,cpu_hours_max=1,gpu_hours_max=0,private=True,
                             internet=False,kernel_sources=[],dataset_sources=[]))


def verify_sources(spec):
    require(spec==dict(definition(),registered_vn=spec['registered_vn']), 'screen definition')


def verify_release(rev,tip):
    for path in [RUN/'protocol.json',REVIEW,METHOD,Path(__file__),*(ROOT/'scripts/v38'/f for f in
                 ('screen_offline.py','screen20_audit.py','test_screen20.py')),*(ROOT/f for f in CODE)]:
        rel=str(path.resolve().relative_to(ROOT))
        require(git('hash-object',str(path))==git('rev-parse',rev+':'+rel)==git('rev-parse',tip+':'+rel),
                'unpublished screen file '+rel)


def register():
    check()
    require(PROOF=='DRAFT_PENDING_REGISTRATION' and not RUN.exists() and not LOCAL.exists()
            and REF not in (D/'LEASE.md').read_text(),'previous attempt')
    save(RUN/'protocol.json',dict(definition(),registered_vn=now()))
    print('Registered locally',digest(RUN/'protocol.json'))


def packet():
    module=sys.modules[__name__]
    offline.protocol(module)
    pin=offline.audit(module)
    require(not PKG.is_symlink() and {f.name for f in PKG.iterdir()}=={'kernel.py','kernel-metadata.json'}
            and all(f.is_file() and not f.is_symlink() for f in PKG.iterdir()),'unexpected payload')
    return dict(job=JOB,sha=pin['kernel'],metadata=pin['metadata'])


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


def main(action):
    with store.control():
        module=sys.modules[__name__]
        if action=='register':
            return register()
        if action=='build':
            require(not any(x.exists() for x in (TICKET,ACK,OUT)),'existing attempt')
            return offline.build(module)
        if action=='submit':
            return submit_once()
        card=packet()
        ticket,ack=read(TICKET),read(ACK)
        require(ack==dict(ticket,acknowledged=ack['acknowledged']) and ticket['ref']==REF
                and ticket['job_sha']==card['sha'] and (D/'LEASE.md').read_text().count(REF+' · CPU')==1,
                'lease identity')
        if action=='status':
            return transport.remote(authenticate(OWNER),card)
        if action=='collect':
            transport.collect(authenticate(OWNER),card,OUT)
            require(read(OUT/'proof.json')['payload']==digest(OUT/'result.json'),'output')
            print('Collected',digest(OUT/'result.json'))
            return
        if action=='audit':
            from .screen20_audit import verify_result
            return offline.preserve(module,verify_result)
        raise ValueError('unknown action')


if __name__=='__main__':
    store.run(main)
