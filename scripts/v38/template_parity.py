"""Check the pinned class against the public SPS example. No claim of binary identity."""
import argparse
import csv
import difflib
import hashlib
import json
import os
import re
import subprocess
import sys
import tarfile
import xml.etree.ElementTree as ET
from pathlib import Path

from scripts.v37.remote import BASE, ROOT, check
from .build_paper import run
from .common import save
from .paper_deps import CACHE, sha

SOURCES = BASE/'.git/v38/sources'


def layout(path, env):
    tree = ET.fromstring(run(path.parent, env, 'pdftotext', '-bbox', str(path), '-'))
    sheets, words = [], []
    for i, page in enumerate(tree.findall('.//{*}page')):
        sheets.append((float(page.get('width')), float(page.get('height'))))
        for word in page.findall('.//{*}word'):
            bbox = [float(word.get(k)) for k in ('xMin','yMin','xMax','yMax')]
            words.append(((i, word.text), bbox))
    assert words and sheets
    assert len(sheets) >= 2
    return sheets[:2], [x for x in words if x[0][0] < 2]


def raster(path, env):
    hashes = []
    for n in ('1','2'):
        raw = subprocess.check_output(['pdftoppm','-singlefile','-f',n,'-l',n,'-r','144',path.name],
                                      cwd=path.parent,env=env)
        assert raw.startswith(b'P6') and len(raw) > 5_000_000
        hashes.append(sha(raw))
    return hashes


def compare(left, right):
    sa, a = left
    sb, b = right
    blocks = difflib.SequenceMatcher(None,[key for key,_ in a],[key for key,_ in b],
                                     autojunk=False).get_matching_blocks()
    gaps = [max(abs(x-y) for x,y in zip(a[i+k][1], b[j+k][1]))
            for i,j,n in blocks for k in range(n)]
    return dict(reference_page_sizes=sa, local_page_sizes=sb,
                reference_words=len(a), local_words=len(b), matched_words_on_same_page=len(gaps),
                exact_coordinates=sum(d==0 for d in gaps), within_0_1_pt=sum(d<=0.1 for d in gaps),
                worst_coordinate_difference_pt=round(max(gaps),6) if gaps else None)


def main(tag):
    check()
    assert re.fullmatch('[a-z0-9-]+',tag)
    folder = CACHE.parent / ('template-'+tag)
    with (ROOT/'docs/v38/source_checks.csv').open() as f:
        ledger = {r['id']:r['sha256'] for r in csv.DictReader(f)}
    used = {}
    def asset(idx, path=None):
        data = (path or SOURCES/idx).read_bytes()
        assert sha(data) == ledger[idx], idx
        used[idx] = ledger[idx]
        return data
    for filename,idx in [('ieeeconf.cls','sps-pin-ieeeconf.cls'),('IEEEtran.cls','ctan-ieeetran'),
                         ('IEEEtran.bst','ctan-bst'),('comment.sty','comment-sty')]:
        asset(idx, CACHE/filename)
    sys.path.insert(0, str(SOURCES.parent/'tools'))
    from bs4 import BeautifulSoup
    page = BeautifulSoup(asset('icme27-kit'),'html.parser')
    block, = page.select('pre')
    source = block.get_text().strip()
    sample = asset('sps-pin-ieeeconf.tex').decode().strip()
    assert sample.count(r'\documentclass[9pt]{ieeeconf}') == 1
    assert source == sample.replace(r'\documentclass[9pt]{ieeeconf}', r'\documentclass[10pt]{ieeeconf}')
    check()
    folder.mkdir(mode=0o700)
    def put(name, data):
        check()
        with (folder/name).open('xb') as handle:
            handle.write(data)
    put('ieeeconf.tex',(source+'\n').encode())
    put('fig1.pdf',asset('sps-pin-fig1.pdf'))
    # The mirror replaced refs.bib. Resolve just the public example's four
    # inline citation labels. The reference and appendix page is out of scope.
    cited = ['IEEEXploreReqs','eWilliams1999','cJones2026','aSmith2026']
    assert all(name in source for name in cited)
    refs = asset('sps-pin-refs.bib')
    assert all(name.encode() not in refs for name in cited)
    bbl = '\n'.join(r'\immediate\write\@auxout{\string\bibcite{'+name+'}{'+str(i)+'}}'
                    for i,name in enumerate(cited,1))
    bbl = '\\makeatletter\n'+bbl+'\n\\makeatother'
    put('ieeeconf.bbl',(bbl+'\n').encode())
    put('reference.pdf',asset('conferencekit'))
    for package in ('siunitx','cleveref'):
        archive = 'texlive-'+package+'.tar.xz'
        asset(archive)
        with tarfile.open(SOURCES/archive,mode='r:xz') as files:
            item = files.getmember('tex/latex/'+package+'/'+package+'.sty')
            assert item.isfile() and item.size < 2_000_000
            with files.extractfile(item) as stream:
                put(package+'.sty',stream.read())
    archive = 'texlive-courier.tar.xz'
    asset(archive)
    needed = {'pcrr7t.tfm','pcrr7t.vf','pcrr8r.tfm','ucrr8a.pfb'}
    with tarfile.open(SOURCES/archive,mode='r:xz') as files:
        for item in files:
            name = Path(item.name).name
            if name in needed:
                assert item.isfile() and item.size < 2_000_000 and item.name.startswith('fonts/')
                with files.extractfile(item) as source_file:
                    put(name,source_file.read())
                needed.remove(name)
    assert not needed
    env = dict(os.environ,TEXMFHOME=str(CACHE), TEXINPUTS='.:'+str(CACHE)+':', BSTINPUTS=str(CACHE)+':',
               SOURCE_DATE_EPOCH='1797307200',FORCE_SOURCE_DATE='1', openout_any='p')
    latex = ['pdflatex','-no-shell-escape','-halt-on-error','-interaction=nonstopmode','ieeeconf.tex']
    run(folder,env,*latex)
    assert (folder/'ieeeconf.bbl').exists()
    for _ in range(4):
        check()
        previously = (folder/'ieeeconf.aux').read_bytes()
        run(folder,env,*latex)
        if previously == (folder/'ieeeconf.aux').read_bytes():
            break
    else:
        raise RuntimeError('Unstable template references')
    log = (folder/'ieeeconf.log').read_text(errors='replace')
    assert not re.search(r'undefined references|Citation .* undefined|multiply defined',log,re.I)
    report = compare(layout(folder/'reference.pdf',env), layout(folder/'ieeeconf.pdf',env))
    report.update(reference_ppm_144=raster(folder/'reference.pdf',env),
                  local_ppm_144=raster(folder/'ieeeconf.pdf',env),
                  poppler=subprocess.check_output(['pdftoppm','-v'],stderr=subprocess.STDOUT,
                                                 text=True).splitlines()[0])
    report.update(inputs=used, sample=hashlib.sha256((folder/'ieeeconf.tex').read_bytes()).hexdigest(),
                  local_pdf=sha((folder/'ieeeconf.pdf').read_bytes()),
                  tex=run(folder,env,'pdflatex','--version').splitlines()[0],
                  scope='Public 10pt example pages 1 and 2 only. Labels from reference PDF. Excludes bibliography, appendix and anonymous mode. No class byte equivalence.')
    save(folder/'comparison.json',report)
    assert report['reference_words'] == report['local_words'] == report['exact_coordinates']
    assert report['reference_ppm_144'] == report['local_ppm_144']
    print({k:v for k,v in report.items() if k!='inputs'})


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--tag',required=True)
    main(parser.parse_args().tag)
