"""Populate only the private SC203 layout cache from public archives, with hash checks."""
import csv
import hashlib
import io
import tarfile
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import urlopen

from scripts.v37.remote import BASE, ROOT, check

CACHE = BASE/'.git/v38/paper/tex'
ARCHIVE = 'https://mirrors.ctan.org/systems/texlive/tlnet/archive/helvetic.tar.xz'
FONT_SHA = '155b23ee6096e32fe7a481500a75269027042abebc3955e7966327c1d1f41db4'
FONTS = {'phvr7t.tfm','phvr7t.vf','phvr8r.tfm','uhvr8a.pfb'}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def get(url,expected):
    assert urlparse(url).scheme=='https' and urlparse(url).hostname in ('raw.githubusercontent.com','mirrors.ctan.org')
    with urlopen(url,timeout=45) as response:
        data=response.read(8000000)
    if sha(data)!=expected:
        raise ValueError('Upstream asset changed. Recheck the version before building.')
    return data


def put(path,raw):
    check()
    assert not path.is_symlink() and path.resolve().is_relative_to(CACHE.resolve())
    if path.exists():
        assert path.read_bytes()==raw
    else:
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as f:
            f.write(raw)


def main():
    check()
    with (ROOT/'docs/v38/source_checks.csv').open() as f:
        rows={r['id']:r for r in csv.DictReader(f)}
    for key,name in [('sps-pin-ieeeconf.cls','ieeeconf.cls'),('ctan-ieeetran','IEEEtran.cls'),
                     ('ctan-bst','IEEEtran.bst'),('comment-sty','comment.sty')]:
        p=CACHE/name
        r=rows[key]
        if p.is_file() and not p.is_symlink():
            assert sha(p.read_bytes())==r['sha256']
        else:
            put(p,get(r['url'],r['sha256']))
    archive=CACHE.parent/'helvetic.tar.xz'
    raw=archive.read_bytes() if archive.is_file() else get(ARCHIVE,FONT_SHA)
    assert sha(raw)==FONT_SHA
    found=set()
    with tarfile.open(fileobj=io.BytesIO(raw),mode='r:xz') as bundle:
        for item in bundle:
            rel=Path(item.name)
            if rel.name not in FONTS:
                continue
            assert item.isfile() and rel.parts[0]=='fonts' and '..' not in rel.parts
            with bundle.extractfile(item) as src:
                put(CACHE/rel,src.read())
            found.add(rel.name)
    assert found==FONTS
    print('Layout cache verified. The SPS class is a pinned mirror, not a signed release.')


if __name__=='__main__':
    main()
