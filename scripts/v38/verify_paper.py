"""Check two independent paper builds, article keys and registered sources offline."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import subprocess
import zipfile

from .make_tables import DOC
from .paper_env import PAPER, check


def require(value, what):
    if not value:
        raise ValueError(what)


def stable_id(url):
    """Link arXiv pages to their files and DOI links to their Crossref records."""
    value = re.sub('^https://(?:doi.org/|api.crossref.org/works/)', 'doi:', url)
    value = re.sub('^https://arxiv.org/(?:abs|pdf)/', 'arxiv:', value)
    if value.startswith('arxiv:'):
        value = re.sub(r'v[0-9]+$', '', value)
    return value.lower()


def references(folder, cache=None):
    with (DOC.parent/'source_checks.csv').open() as stream:
        entries = list(csv.DictReader(stream))
    registry = {stable_id(row['url']) for row in entries}
    if cache is not None:
        for row in entries:
            f = cache/row['id']
            require(f.resolve().parent==cache.resolve() and not f.is_symlink(), 'cache path')
            require(hashlib.sha256(f.read_bytes()).hexdigest()==row['sha256'], 'source '+row['id'])
    tex = (folder/'main.tex').read_text()
    cited = {s for group in re.findall(r'\\cite\{([^}]+)\}',tex) for s in group.split(',')}
    records = re.findall(r'@\w+\{([^,]+),(.*?)(?=\n@|\Z)',(folder/'references.bib').read_text(),re.S)
    items = re.findall(r'\\bibitem\{([^}]+)\}',(folder/'main.bbl').read_text())
    checked = re.findall(r'^\| (\w+) \| (\[.*)$',(DOC/'CITATION_CHECK.md').read_text(),re.M)
    require(len(cited)==len(records)==len(checked)==len(items)>0, 'citation count or duplicates')
    require(cited==set(dict(records))==set(dict(checked))==set(items), 'citation keys')
    for key, line in checked:
        # DOI names can include parentheses. A citation row ends its link at a space.
        urls = re.findall(r'\]\((https?://\S+)\)(?=\s|$)',line)
        require(urls and all(stable_id(u) in registry for u in urls), 'source URL '+key)
        for version in re.findall(r'arXiv ([\w./]+v\d+)',dict(records)[key]):
            require('https://arxiv.org/abs/'+version in urls, 'preprint version '+key)
    return len(cited)


def panel_package(tex, names, run, endpoint):
    """Both CSVs and the four table fragments belong to the same evidence cut."""
    counts = [tex.count(r'\datarows{'+run+'_'+suffix+'}') for suffix in
              ('absolute','matched','effects',endpoint)]
    counts += [names.count(run+'_'+stem+'.csv') for stem in ('policies','diagnostics')]
    require(all(n==0 for n in counts) or all(n==1 for n in counts), 'incomplete '+endpoint+' supplement')


def phase_package(tex, names):
    panel_package(tex, names, 'r32', 'phase')


def verify(left,right,*,cache=None,public=False):
    check()
    require(left.resolve()!=right.resolve(), 'distinct build directories')
    for root in (left,right):
        require(root.resolve().parent==PAPER and not root.is_symlink(), 'build location')
        for key in ('main.tex','supplement.tex','references.bib'):
            require((root/key).read_bytes()==(DOC/key).read_bytes(), 'stale '+key)
    data=json.loads((left/'checks.json').read_bytes())
    for filename in ('main.pdf','supplement.pdf','supplement.zip','checks.json'):
        buf=(left/filename).read_bytes()
        require(buf==(right/filename).read_bytes(), 'different rebuild '+filename)
        if filename=='checks.json':
            continue
        expected=data['zip_sha256'] if filename.endswith('.zip') else data[filename[:-4]]['sha256']
        require(hashlib.sha256(buf).hexdigest()==expected, 'build checksum '+filename)
        if public and filename.endswith('.pdf'):
            require(buf==(DOC/filename).read_bytes(), 'stale manuscript '+filename)
    with zipfile.ZipFile(left/'supplement.zip') as package:
        files={'supplement.pdf':left/'supplement.pdf'}
        files.update({f.name:f for f in (DOC/'generated').glob('*.csv')})
        require(('r30_projection.csv' in files) == (r'\datarows{r30_summary}' in
                (left/'supplement.tex').read_text()), 'projection table and CSV must travel together')
        tex=(left/'supplement.tex').read_text()
        phase_package(tex,package.namelist())
        panel_package(tex,package.namelist(),'r34','moments')
        panel_package(tex,package.namelist(),'r35','balance')
        panel_package(tex,package.namelist(),'r36','agreement')
        require(sorted(package.namelist())==sorted(files) and package.testzip() is None,'supplement roster')
        for name,path in files.items():
            require(package.read(name)==path.read_bytes(), 'archive mismatch '+name)
    page=subprocess.check_output(['pdftotext','-raw','-f','1','-l','1',str(left/'main.pdf'),'-'],text=True)
    full=subprocess.check_output(['pdftotext','-raw',str(left/'main.pdf'),'-'],text=True)
    disclosure=re.search(r'Acknowledgments(.*?)References',full,re.S)
    require(disclosure is not None,'missing disclosure')
    marked=' '.join(re.sub(r' \d+ *$', '',disclosure[1],flags=re.M).replace('-\n','').split())
    require(all(w in marked for w in ('OpenAI Codex','abstract','supplement','code','figure','tables')),
            'incomplete disclosure')
    abstract=re.search(r'Abstract +1\n(.*?)\n1\. Introduction',page,re.S)
    require(abstract,'abstract boundaries')
    words=re.sub(r' \d+ *$', '', abstract[1],flags=re.M).replace('-\n','').split()
    require(100<=len(words)<=150,'abstract length')
    return dict(words=len(words),citations=references(left,cache),**data)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('first')
    parser.add_argument('second')
    parser.add_argument('--cache',action='store_true',help='Also verify private cached source bytes.')
    parser.add_argument('--check-pdfs',action='store_true',help='Compare the PDFs in docs with both builds.')
    opt=parser.parse_args()
    print(verify(PAPER/opt.first,PAPER/opt.second,
                 cache=PAPER.parent/'sources' if opt.cache else None,public=opt.check_pdfs))
