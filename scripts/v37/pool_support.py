"""Package scoring dependencies and receipts from the original private runs, by digest."""
import hashlib
import json
from pathlib import Path
import tarfile
import requests

from .remote import CACHE, OWNER, PRIMARY, authenticate, check, output_pages
from .build_val import R
from .stage_val_pool import STAGE, digest

WHEELS='sc203-v5-c3d-public-wheels-v1'
SCORE='sc203-v5-c3-score-r1'


def prepare():
    check()
    assert OWNER==PRIMARY
    api=authenticate(PRIMARY)
    storage=STAGE/'support'
    storage.mkdir(parents=True,exist_ok=True,mode=0o700)
    approved=set(json.loads((CACHE/'catalog.json').read_bytes())[PRIMARY+'/'+WHEELS])
    paths={}
    for page in output_pages(api,PRIMARY+'/'+WHEELS):
        for obj in page.files:
            k=obj.file_name
            assert k in approved and Path(k).parent==Path('wheels')
            assert k.endswith('.whl') or k=='wheels/c3d-wheel-lock.json'
            path=storage/Path(k).name
            if not path.exists():
                check()
                try:
                    response=requests.get(obj.url,timeout=150)
                except requests.RequestException as exc:
                    raise RuntimeError('Wheel transfer '+type(exc).__name__) from None
                if response.status_code!=200:
                    raise RuntimeError('Wheel HTTP '+str(response.status_code))
                with path.open('xb') as stream:
                    stream.write(response.content)
            paths[k]=path
    assert set(paths)==approved
    lock=paths['wheels/c3d-wheel-lock.json']
    assert set(json.loads(lock.read_bytes()))=={p.name for p in paths.values() if p!=lock}
    prior=CACHE/'pull'/SCORE/'c3b'
    protocol=json.loads((R/'protocol_A1.json').read_bytes())
    for name,h in protocol['scores'].items():
        assert digest(prior/name)==h
        paths[SCORE+'/'+name]=prior/name
    paths[SCORE+'/embeddings.npz']=prior/'embeddings.npz'
    for i in (0,1):
        name=f'parity{i}.json'
        assert json.loads((R/name).read_bytes())['protocol']==digest(R/'protocol_A1.json')
        paths[name]=R/name
    bundle=STAGE/'val_support.tar'
    if not bundle.exists():
        tmp=STAGE/'val_support.tar.part'
        with tarfile.open(tmp,'x',format=tarfile.USTAR_FORMAT) as archive:
            for name,item in sorted(paths.items()):
                member=tarfile.TarInfo('support/'+name)
                member.size=item.stat().st_size
                member.mode=0o600
                with item.open('rb') as stream:
                    archive.addfile(member,stream)
        tmp.rename(bundle)
    hashes={'support/'+name:digest(path) for name,path in paths.items()}
    with tarfile.open(bundle,'r') as archive:
        assert archive.getnames()==sorted(hashes)
        for m in archive.getmembers():
            assert m.isfile()
            with archive.extractfile(m) as stream:
                assert hashlib.file_digest(stream,'sha256').hexdigest()==hashes[m.name]
    bound=dict(files=hashes,archive_sha256=digest(bundle))
    dest=STAGE/'support.json'
    if dest.exists():
        assert json.loads(dest.read_bytes())==bound
    else:
        with dest.open('x') as stream:
            json.dump(bound,stream,indent=2)
    print('Verified',len(hashes),'files',bundle.stat().st_size,bound['archive_sha256'])


if __name__=='__main__':
    prepare()
