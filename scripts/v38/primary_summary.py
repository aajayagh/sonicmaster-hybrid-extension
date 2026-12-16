"""Primary-account transport. Execute the original summary bytes and audit actual receipts."""
import contextlib
from datetime import datetime
import io
import json
import requests

from scripts.v37.remote import authenticate, now, output_pages, state
from . import audit29, audit31, audit32, primary_store as store, service21
from .audit import hold, require
from .common import D, PRIMARY, check, digest, git, read, save
from .dispatch import encode, inventory, sha
from .round21 import verify_unassigned
from .screen_offline import unpack
from .x_reference29 import verified_prior

AUDITS = {'r29':audit29, 'r31':audit31, 'r32':audit32}


def route(tag, original, metadata):
    """Change two routing fields only. Reject extra sources and different worker names."""
    plan = store.plan(tag)
    require(original['role']=='summary' and original['ref']==plan['old_ref']==metadata['id'] and
            original['datasets']==plan['original_datasets']==metadata['dataset_sources'] and
            original['slug']==metadata['title']==plan['ref'].split('/')[1] and
            metadata['is_private'] and not original['gpu'] and not original['kernels'] and
            not any(metadata.get(s) for s in ('kernel_sources','competition_sources','model_sources',
                                               'enable_internet','enable_tpu','enable_gpu')), 'metadata')
    return (dict(original,owner=PRIMARY,ref=plan['ref'],datasets=plan['datasets']),
            dict(metadata,id=plan['ref'],dataset_sources=plan['datasets']))


def packet(tag, create=False):
    trial = store.TRIALS[tag]
    rev,cfg = trial.protocol(True)
    folder,pin,ticket,ack,out = trial.paths('summary')
    pack = store.primary_phase if tag=='r32' else trial
    files,meta,code,card = pack.package('summary',rev,cfg)
    old = trial.assignment('summary')
    job,actual = route(tag,old,meta)
    require(card['job']==old and unpack(code)==files and card['sha']==sha(code) and
            sha(files['plans.json'])==cfg['inputs']['r25_manifest']==read(store.RECORD)['prior']['manifest']
            and sha(files['spec'+tag[1:]+'.json'])==trial.PROOF, 'reference worker')
    if create:
        require(not any(p.exists() for p in (folder,pin,ticket,ack,out)), 'already built')
        check()
        folder.mkdir(mode=0o700,parents=True,exist_ok=False)
        with (folder/'kernel.py').open('xb') as f:
            f.write(code)
        save(folder/'kernel-metadata.json',actual)
        save(pin,dict(card,job=job,transport=digest(store.RECORD),
                      metadata=digest(folder/'kernel-metadata.json')))
    require(not folder.is_symlink() and {p.name for p in folder.iterdir()}=={'kernel.py','kernel-metadata.json'}
            and all(p.is_file() and not p.is_symlink() for p in folder.iterdir())
            and read(folder/'kernel-metadata.json')==actual and (folder/'kernel.py').read_bytes()==code,
            'modified package')
    record = read(pin)
    require(record==dict(card,job=job,transport=digest(store.RECORD),
                         metadata=digest(folder/'kernel-metadata.json')), 'pin mismatch')
    return record


def capacity(api, live, snap):
    from kagglesdk.kernels.types.kernels_api_service import ApiGetKernelRequest
    cpu = gpu = 0
    for ref,status in live.items():
        require(ref.startswith(PRIMARY+'/') and status in ('QUEUED','PENDING','RUNNING','STARTING','SUBMITTED'),
                'unknown state')
        req = ApiGetKernelRequest()
        req.user_name,req.kernel_slug = ref.split('/')
        with api.build_kaggle_client() as client:
            meta = client.kernels.kernels_api_client.get_kernel(req).metadata
        require(meta.ref==ref and meta.current_version_number>=1 and not meta.enable_tpu, 'unknown allocation')
        gpu += int(bool(meta.enable_gpu))
        cpu += int(not meta.enable_gpu)
    require(snap['active']==len(live)==cpu+gpu and cpu<5 and gpu<=2 and
            snap['owner']==PRIMARY and snap['quota']['available_hours']>=0, 'capacity')
    return cpu,gpu


def submit_job(api, folder, ticket, ack, out, card, tag):
    check()
    for s in ('WAKE_READS','STATE','NEXT_ACTIONS','PLAN_V38','LEASE','OWNERSHIP','BLOCKED_FOR_BAO'):
        (D/(s+'.md')).read_text()
    j = card['job']
    ref = j['ref']
    plan = store.plan(tag)
    leases = (D/'LEASE.md').read_text()
    require(ref==plan['ref'] and j['owner']==PRIMARY and not j['gpu'] and
            j['datasets']==plan['datasets'] and not j['kernels'] and
            all(s not in leases for s in (ref,plan['old_ref'])) and
            not any(p.exists() for p in (ticket,ack,out)), 'existing job or routing error')
    prior = store.verified('r25',api)
    require(prior['manifest']==read(store.RECORD)['prior']['manifest'], 'prior packet')
    if tag!='r30':
        stage = store.verified(tag,api)
        require(stage['manifest']==card['source']['manifest'], 'stage mismatch')
    current,live,snap = inventory(api,PRIMARY,folder=store.LOCAL)
    require(ref not in current, 'job already listed')
    verify_unassigned(api,j)
    cpu,gpu = capacity(api,live,snap)
    require(digest(folder/'kernel.py')==card['sha'] and digest(folder/'kernel-metadata.json')==card['metadata']
            and card['transport']==digest(store.RECORD), 'preflight change')
    data = dict(snap,ref=ref,job_sha=card['sha'],cpu_active=cpu,gpu_active=gpu,gpu=False,
                transport=card['transport'])
    save(ticket,data)
    check()
    with (D/'LEASE.md').open('a') as f:
        f.write(f"\n- {data['time']} {ref} · CPU · {cpu} CPU và {gpu} GPU kể cả hàng đợi. "
                f"Quota API còn {data['quota']['available_hours']:.5f} giờ GPU. SHA-256 {data['job_sha']}. "
                f"Điều phối {data['transport']}.\n")
    check()
    try:
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            reply = api.kernels_push(str(folder))
    except requests.HTTPError as err:
        save(store.LOCAL/'errors'/j['slug'],dict(ref=ref,http=err.response.status_code,job_sha=card['sha'],
                                                time=now(),retry_after=err.response.headers.get('Retry-After')))
        raise
    require(not getattr(reply,'error',''), 'push failed')
    save(ack,dict(data,acknowledged=now()))
    print('Submitted once',ref,card['sha'])


def identity(ticket, ack, card, revision):
    entry = read(ticket)
    accepted = read(ack)
    ref = card['job']['ref']
    require(accepted==dict(entry,acknowledged=accepted['acknowledged']) and
            entry['ref']==ref and entry['job_sha']==card['sha'] and entry['owner']==PRIMARY and
            not entry['gpu'] and entry['transport']==card['transport']==digest(store.RECORD) and
            0<=entry['cpu_active']<5 and 0<=entry['gpu_active']<=2 and
            entry['active']==entry['cpu_active']+entry['gpu_active'], 'acknowledgement')
    dates = [datetime.fromisoformat(v) for v in (read(store.RECORD)['registered_vn'],
             git('log','-1','--format=%cI',revision),entry['time'],accepted['acknowledged'])]
    require(dates==sorted(dates) and sum(ref+' · CPU' in s and entry['time'] in s and
            card['sha'] in s and entry['transport'] in s for s in (D/'LEASE.md').read_text().splitlines())==1,
            'registration or lease')
    return accepted


def remote(api,card):
    j = card['job']
    service21.remote(api,j,card['sha'])
    status = state(api,j['ref'])
    print(now(),j['ref'],status,flush=True)
    return status


def collect(api,card,out):
    check()
    require(remote(api,card)=='COMPLETE','incomplete worker')
    j = card['job']
    out.mkdir(mode=0o700,parents=True,exist_ok=True)
    meta = dict(ref=j['ref'],version=1,private=True,gpu=False,internet=False,sha256=card['sha'])
    hold(out/'remote.json',encode(meta))
    wanted = {'proof.json','result.json'}
    seen = set()
    for page in output_pages(api,j['ref']):
        for item in page.files:
            name = item.file_name
            if name not in wanted:
                continue
            require(name not in seen, 'duplicate output')
            seen.add(name)
            if not (out/name).exists():
                response = requests.get(item.url,timeout=120)
                response.raise_for_status()
                json.loads(response.content)
                hold(out/name,response.content)
    require(seen==wanted, 'missing output')


def summary(tag,card,accepted):
    trial = store.TRIALS[tag]
    out = trial.paths('summary')[-1]
    result = out/'result.json'
    proof = read(out/'proof.json')
    cfg = read(trial.RUN/'protocol.json')
    meta = read(out/'remote.json')
    require(meta==dict(ref=card['job']['ref'],version=1,private=True,gpu=False,internet=False,sha256=card['sha'])
            and proof['role']=='summary' and proof['protocol']==trial.PROOF==read(result)['protocol']
            and proof['revision']==card['source']['revision'] and proof['build']==card['build']
            and proof['gpu'] is False and 0<proof['elapsed']<3600*cfg['compute']['cpu_hours_max']
            and proof['weights']==cfg['weights'] and proof['payload']==digest(result), 'summary proof')
    return dict(remote=meta,proof=proof,time=accepted['time'],ack=accepted['acknowledged'],
                source=card['source'],metadata=card['metadata'],gpu_free=accepted['quota']['available_hours'])


def render_jobs(tag,rev):
    registered = datetime.fromisoformat(git('log','-1','--format=%cI',rev))
    roles = ('render',) if tag=='r29' else tuple(store.TRIALS[tag].GROUPS)
    return [AUDITS[tag].bound(role,registered) for role in roles]


def final(tag,api,back,transport):
    trial = store.TRIALS[tag]
    review = AUDITS[tag]
    rev,cfg = trial.protocol(True)
    jobs = render_jobs(tag,rev)
    prior = store.verified('r25',api)
    stage = store.verified(tag,api)
    elapsed = sum(j['proof']['elapsed'] for j in jobs+[back])
    require(all(j['ack']<=stage['time'] for j in jobs) and max(prior['time'],stage['time'])<=back['time']
            and 0<elapsed<cfg['compute']['cpu_hours_max']*3600, 'timing')
    out = trial.paths('summary')[-1]/'result.json'
    data = read(out)
    checks = review.verify_result(data,cfg)
    tech,source = data['technical'],back['source']
    require(stage['manifest']==tech['manifest']==source['manifest'] and
            prior['manifest']==cfg['inputs']['r25_manifest'] and
            tech['network']==source['network'], 'input bindings')
    details = dict(gpu_seconds=0)
    old,_,_ = verified_prior(cfg)
    focus = review.FOCUS[:4]
    if tag=='r29':
        front, = jobs
        require(front['proof']['network_sha']==tech['network'] and
                front['proof']['payload']==tech['render']==source['render'], 'stereo inputs')
    elif tag=='r31':
        early = audit31.training()
        binding = read(trial.panel.BIND)
        require(early['network']==early['jobs'][0]['proof']['payload']==tech['network'] and
                digest(trial.panel.BIND)==tech['prior']==source['prior'] and
                binding['protocol']==trial.panel.PROOF and binding['order']==cfg['inputs']['order'] and
                binding['weights']==cfg['weights'], 'training or prior')
        for job,(role,arms) in zip(jobs,trial.GROUPS.items(),strict=True):
            proof = job['proof']
            require(early['permissions'][-1]['time']<=job['time'] and proof['network_sha']==early['network']
                    and proof['role']==role and proof['arms']==list(arms) and
                    proof['payload']==tech['render'][role]==source['render'][role], 'render roster')
        jobs = early['jobs'] + jobs
        details = dict(network=early['network'], training=digest(trial.RUN/'training.json'),
                       permissions=early['permissions'],gpu_seconds=early['gpu_seconds'])
    elif tag=='r32':
        old,_,baseline,provenance = store.primary_phase.previous(cfg)
        require(len(old['points'])==202 and cfg['inputs']['fitboth']==tech['network'] and
                tech['prior']==provenance==source['prior'] and
                sha(encode(baseline))==tech['fixed_exports']==source['fixed_exports'],'prior evidence')
        for job,(role,arms) in zip(jobs,trial.GROUPS.items(),strict=True):
            proof = job['proof']
            require(proof['network_sha']==tech['network'] and proof['role']==role and
                    proof['arms']==list(arms) and proof['payload']==tech['render'][role]==source['render'][role],
                    'phase rendering')
        details = dict(gpu_seconds=0,network=tech['network'],prior=provenance)
        focus = review.FOCUS[:5]
    else:
        raise ValueError('unknown study')
    for arm,row in old['points'].items():
        fields = ('pq','ssim','kl1000','fad_clap') if arm in (*focus,'X') else ('pq','ssim')
        require(all(abs(row[k]-data['systems'][arm][k])<=cfg['tolerances'][k] for k in fields),'point drift')
    for arm,row in old['guards'].items():
        require(all(abs(v-data['guards'][arm][t]['guard'])<=cfg['tolerances']['guard']
                    for t,v in row.items()),'guard drift')
    receipt = dict(protocol_commit=rev,protocol=trial.PROOF,jobs=jobs+[back],stage=stage,prior_stage=prior,
                   transport=digest(store.RECORD),transport_commit=transport,
                   cpu_worker_wall_seconds=elapsed,**details)
    hold(trial.RUN/'receipts.json',encode(receipt))
    hold(trial.RUN/'result.json',out.read_bytes())
    print('Verified',digest(out),checks)


def main(action,tag):
    with store.control():
        require(tag in AUDITS,'study')
        transport = store.released()
        trial = store.TRIALS[tag]
        folder,_,ticket,ack,out = trial.paths('summary')
        card = packet(tag,create=action=='build')
        if action=='build':
            print('Original code',card['sha'],card['job']['ref'])
            return
        api = authenticate(PRIMARY)
        if action=='submit':
            jobs = render_jobs(tag,card['source']['revision'])
            require(sum(j['proof']['elapsed'] for j in jobs) <
                    read(trial.RUN/'protocol.json')['compute']['cpu_hours_max']*3600, 'CPU time')
            submit_job(api,folder,ticket,ack,out,card,tag)
            return
        accepted = identity(ticket,ack,card,transport)
        if action=='status':
            remote(api,card)
        elif action=='collect':
            collect(api,card,out)
            print('Verified',summary(tag,card,accepted)['proof']['elapsed'])
        elif action=='audit':
            final(tag,api,summary(tag,card,accepted),transport)
        else:
            raise ValueError('action')


if __name__=='__main__':
    store.run(main)
