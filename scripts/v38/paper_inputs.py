"""Audit TeX file recorder traces for a pair of drafts, without reading any model data."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import zipfile

from .paper_env import ROOT,PAPER,check
from .make_tables import DOC,git
from .verify_paper import verify,require


def signature(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def fingerprint(entries):
    wire=json.dumps(entries,sort_keys=True,separators=(',',':')).encode()
    return hashlib.sha256(wire).hexdigest()


def installed():
    def tex(variable):
        val=subprocess.check_output(['kpsewhich','-var-value='+variable],text=True).strip()
        require(val and Path(val).is_absolute(),'TeX tree')
        return Path(val).resolve()
    return {name:tex(name) for name in ('TEXMFDIST','TEXMFSYSVAR','TEXMFSYSCONFIG','TEXMFROOT')}


def classify(path,root,system,tex):
    """Accept only the generated manuscript, locked assets and system TeX trees."""
    if path.is_relative_to(root):
        label=path.relative_to(root)
        if label.name in {'main.aux','main.bbl','supplement.aux','main.out','supplement.out'} and len(label.parts)==1:
            return 'intermediate',str(label)
        if str(label) in ('main.tex','supplement.tex','references.bib') or (
                len(label.parts)==2 and label.parts[0]=='generated' and label.suffix in ('.tex','.csv')):
            return 'source',str(label)
        raise ValueError('Unexpected project input')
    if path.is_relative_to(tex):
        label=path.relative_to(tex)
        require(str(label) in ('comment.sty','IEEEtran.cls','ieeeconf.cls','IEEEtran.bst') or
                (label.parts[0]=='fonts' and label.name in ('phvr7t.tfm','phvr8r.tfm','phvr7t.vf','uhvr8a.pfb')),
                'Unregistered local dependency')
        return 'pinned',str(label)
    for name,tree in system.items():
        if name=='TEXMFROOT':
            if path==tree/'texmf.cnf':
                return 'system','TEXMFROOT/texmf.cnf'
        elif path.is_relative_to(tree):
            return 'system',name+'/'+str(path.relative_to(tree))
    raise ValueError('Input outside the draft, pinned cache and system TeX')


def inputs(folder):
    require(folder.parent==PAPER and folder.resolve()==folder and (folder/'empty-home').is_dir(),
            'Use a new --isolated build in this checkout')
    system=installed()
    tex=PAPER/'tex'
    inventory={n:{} for n in ('source','pinned','system','intermediate')}
    usage={}
    def add(p):
        path=(folder/p).resolve()
        group,label=classify(path,folder,system,tex)
        require(path.is_file(),'Non-regular dependency')
        h=signature(path)
        if group=='source':
            rel=str((DOC/label).relative_to(ROOT))
            require(hashlib.sha256(git('show','HEAD:'+rel)).hexdigest()==h,'Uncommitted paper input '+label)
        require(inventory[group].setdefault(label,h)==h,'Conflicting input')
        return group,label
    for name in ('main','supplement'):
        lines=(folder/(name+'.fls')).read_text().splitlines()
        require(lines[0]=='PWD '+str(folder),'Unexpected working directory')
        files={add(row[6:]) for row in lines if row.startswith('INPUT ')}
        require(('source',name+'.tex') in files and ('source','generated/values.tex') in files,
                'Missing source or generated macros')
        require({('pinned','ieeeconf.cls'),('pinned','IEEEtran.cls'),('pinned','comment.sty')}<=files,
                'Class or package shadowed')
        usage[name]=dict(unique=len(files),generated_tables_and_macros=sum(
            group=='source' and label.startswith('generated/') for group,label in files))
    log=(folder/'main.blg').read_text(errors='replace')
    require(re.findall(r'Database file #\d+: ([^\n]+)',log)==['references.bib'],'Unexpected BibTeX input')
    require(re.findall(r'The style file: ([^\n]+)',log)==['IEEEtran.bst'],'Unexpected style')
    add(Path('references.bib'))
    add(tex/'IEEEtran.bst')
    with zipfile.ZipFile(folder/'supplement.zip') as z:
        for name in z.namelist():
            if name.endswith('.csv'):
                require(Path(name).name==name,'Unexpected CSV location')
                add(Path('generated')/name)
    return dict(usage=usage,groups={group:dict(count=len(records),sha256=fingerprint(records))
                                   for group,records in inventory.items()},dependencies=inventory['pinned'])


def examine(left,right):
    check()
    require(left!=right and all(re.fullmatch('[a-zA-Z0-9-]+',k) for k in (left,right)),'Use two distinct tags')
    dirs=PAPER/left,PAPER/right
    receipt=verify(*dirs,public=True)
    a,b=map(inputs,dirs)
    require(a==b,'TeX dependency list or content diverged')
    versions={k:subprocess.check_output([k,'--version'],text=True).splitlines()[0] for k in ('pdflatex','bibtex')}
    return dict(method='Two fresh homes and minimal TeX environments on one system. '
                 'Final pdfTeX pass traced for each PDF, BibTeX names checked from the log and pinned style, '
                 'paper inputs compared with Git. Not a cross-platform reproduction.',
                source_revision=git('log','-1','--format=%H','--','docs/v38/paper/main.tex').decode().strip(),
                versions=versions,receipt=receipt,**a)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('left')
    parser.add_argument('right')
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--new-record')
    mode.add_argument('--check-record')
    args=parser.parse_args()
    record=examine(args.left,args.right)
    label=args.new_record or args.check_record
    if label is not None:
        require(re.fullmatch('r[0-9]{2}',label),'Use the last development round')
    if args.check_record is not None:
        wanted=json.loads((DOC/('build_inputs_'+label+'.json')).read_text())
        require(record==wanted,'Isolated build inputs differ from the reference environment')
    if args.new_record is not None:
        check()
        with (DOC/('build_inputs_'+args.new_record+'.json')).open('x') as stream:
            json.dump(record,stream,indent=2,allow_nan=False)
            stream.write('\n')
    print(json.dumps(record,indent=2))
