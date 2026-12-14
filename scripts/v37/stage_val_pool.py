"""Transfer only the 560 C3 development cases as opaque files. Never decode audio here."""
import contextlib
from concurrent.futures import ThreadPoolExecutor
import hashlib
import io
import json
from pathlib import Path
import sys
import tarfile

import requests

from .inputs import registered, receipt
from .remote import BASE, CACHE, OWNER, PRIMARY, ROOT, authenticate, check, now, output_pages
from scripts.extension.v5_c3_jobs import VAL

NAME = 'sc203-v37-val560-r1'
STAGE = CACHE / 'val560-transfer'
PACKAGE = STAGE / NAME
JOURNAL = ROOT / 'docs/v37/ACCESS.jsonl'


def digest(p):
    with p.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def plan():
    refs = json.loads(receipt())['files']
    registry = json.loads(registered()[VAL+'/c3b_registered.json'])
    gt = registry['gt_a0_manifest.csv']['rows']
    inputs = {r['sample_id']+'_input.flac':r['input_sha256'] for r in gt}
    clean = {r['source_id']+'_clean.flac' for r in gt}
    assert len(inputs)==560 and len(clean)==80 and set(refs)==set(inputs)|clean
    assert all(refs[k]==h for k,h in inputs.items())
    result = {'references/'+k:h for k,h in refs.items()}
    for r in gt:
        name = r['path']
        assert name == 'a0_gt_s'+str(r['shard'])+'/'+r['sample_id']+'.flac'
        result[name] = r['sha256']
    assert len(result)==1200
    return result


def collect(api):
    files = plan()
    local = {}
    missing = {}
    for name,h in files.items():
        f = Path(name)
        if f.parent.name=='references':
            src = BASE/'.git/v36-transfer/val-native'/f.name.replace('_input.flac','.flac')
            if not f.name.endswith('_input.flac') or not src.is_file():
                missing['c3b_references/'+f.name] = name
                continue
        else:
            src = BASE/'.git/v36-delivery/gt/audio'/f.name
        if digest(src)!=h:
            raise ValueError('Existing Val file differs from registered digest')
        local[name] = src
    print('Verified local originals',len(local),'requested from ref-r1',len(missing),flush=True)
    cache=STAGE/'verified'
    cache.mkdir(parents=True,exist_ok=True,mode=0o700)
    required={k for k,n in missing.items() if not (cache/Path(n).name).exists()}
    urls = {f.file_name:f.url for page in output_pages(api,PRIMARY+'/sc203-v37-ref-r1')
            for f in page.files if f.file_name in required} if required else {}
    assert set(urls)==required

    def transfer(key):
        name=missing[key]
        target=cache/Path(name).name
        if not target.exists():
            check()
            try:
                response=requests.get(urls[key],timeout=120)
            except requests.RequestException as exc:
                raise RuntimeError('Val transport '+type(exc).__name__) from None
            if response.status_code!=200 or hashlib.sha256(response.content).hexdigest()!=files[name]:
                raise ValueError('Val transport or digest error, HTTP '+str(response.status_code))
            check()
            with target.open('xb') as dest:
                dest.write(response.content)
        if digest(target)!=files[name]:
            raise ValueError('Unexpected cached file')
        return name,target

    with ThreadPoolExecutor(max_workers=4) as pool:
        for i,(name,src) in enumerate(pool.map(transfer,missing),1):
            local[name]=src
            if i%80==0:
                print('Verified transfer',i,'of',len(missing),flush=True)
    assert set(local)==set(files)
    check()
    PACKAGE.mkdir(exist_ok=True,mode=0o700)
    bundle=PACKAGE/'val560.tar'
    if not bundle.exists():
        tmp=STAGE/'val560.tar.part'
        with tarfile.open(tmp,'x',format=tarfile.USTAR_FORMAT) as archive:
            for i,name in enumerate(sorted(local)):
                if i%40==0:
                    check()
                src=local[name]
                member=tarfile.TarInfo(name)
                member.size=src.stat().st_size
                member.mode=0o600
                with src.open('rb') as handle:
                    archive.addfile(member,handle)
        tmp.rename(bundle)
    with tarfile.open(bundle,'r') as archive:
        assert archive.getnames()==sorted(files)
        for member in archive.getmembers():
            assert member.isfile()
            with archive.extractfile(member) as stream:
                assert hashlib.file_digest(stream,'sha256').hexdigest()==files[member.name]
    info=dict(archive_sha256=digest(bundle),files=files,clips=560,sources=80)
    meta=dict(id=PRIMARY+'/'+NAME,title='SC203 V37 Val560 R1',licenses=[{'name':'other'}],
              description='Private SC203 C3 validation subset only. Original amaai-lab/SonicMasterDataset validation '
                          'FLAC files (CC BY 2.0, revision 04cc0dd51ff748b41373308d9ee152796c840233) and pre-existing '
                          'frozen SonicMaster A0 GT outputs. No external distribution.')
    for name,d in [('pool_val560.json',info),('dataset-metadata.json',meta)]:
        p=PACKAGE/name
        if p.exists():
            assert json.loads(p.read_bytes())==d
        else:
            with p.open('x') as stream:
                json.dump(d,stream,indent=2)
    print('All 1200 digests verified',bundle.stat().st_size,info['archive_sha256'])


def upload(api):
    check()
    assert OWNER==PRIMARY
    support=json.loads((STAGE/'support.json').read_bytes())
    source=STAGE/'val_support.tar'
    assert digest(source)==support['archive_sha256']
    dest=PACKAGE/source.name
    if not dest.exists():
        dest.hardlink_to(source)
    assert digest(dest)==support['archive_sha256']
    assert {p.name for p in PACKAGE.iterdir()}=={'pool_val560.json','val560.tar','val_support.tar','dataset-metadata.json'}
    info=json.loads((PACKAGE/'pool_val560.json').read_bytes())
    assert info['files']==plan() and digest(PACKAGE/'val560.tar')==info['archive_sha256']
    assert json.loads((PACKAGE/'dataset-metadata.json').read_bytes())['id']==PRIMARY+'/'+NAME
    assert not any(d.ref==PRIMARY+'/'+NAME for d in api.dataset_list(mine=True,search=NAME))
    intent=STAGE/'intent.json'
    rec=dict(action='private_stage',owner=PRIMARY,dataset=NAME,private=True,scope='C3 Val 80x7, paired clean and A0',
             archive_sha256=info['archive_sha256'],manifest_sha256=digest(PACKAGE/'pool_val560.json'),
             support_sha256=support['archive_sha256'])
    check()
    with intent.open('x') as stream:
        json.dump(rec,stream)
    with JOURNAL.open('a') as out:
        print(json.dumps(dict(rec,phase='intent',time=now())),file=out)
    try:
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            result=api.dataset_create_new(str(PACKAGE),public=False,quiet=True,convert_to_csv=False)
    except Exception as exc:
        raise SystemExit('Private staging '+type(exc).__name__+' — reconcile before proceeding') from None
    if getattr(result,'error',''):
        raise RuntimeError('Private staging rejected')
    print('Private staging submitted',NAME)


if __name__=='__main__':
    check()
    assert OWNER==PRIMARY
    {'collect':collect,'upload':upload}[sys.argv[1]](authenticate(PRIMARY))
