"""Build an internal anonymous draft with a supplied SPS v1.1 class and no shell escape."""
from pathlib import Path
import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile

from .make_tables import DOC, ROOT, FOLLOWUPS
from .paper_env import PAPER, check


def run(where,env,*cmd):
    res=subprocess.run(cmd,cwd=where,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf-8',errors='replace')
    if res.returncode:
        raise RuntimeError(str(cmd[0])+' failed\n'+'\n'.join(res.stdout.splitlines()[-12:]))
    return res.stdout


def pdf_check(tmp,env,name,limit):
    pdf=name+'.pdf'
    details=run(tmp,env,'pdfinfo',pdf)
    title=re.search(r'^\\title\{(.*)\}$',(tmp/(name+'.tex')).read_text(),re.M)[1]
    title=title.replace(r'\texorpdfstring{\\}{ }',' ')
    assert re.search(r'^Title:\s+(.+)$',details,re.M)[1].strip()==title, 'PDF title'
    assert re.search(r'^Author:\s+Author names withheld for review$',details,re.M), 'PDF author'
    n=int(re.search(r'Pages:\s+(\d+)',details).group(1))
    assert n>0 and (limit is None or n<=limit) and '612 x 792 pts' in details
    fonts=run(tmp,env,'pdffonts',pdf).splitlines()[2:]
    assert fonts and all(row.split()[-5]=='yes' and 'Type 3' not in row for row in fonts)
    content=run(tmp,env,'pdftotext',pdf,'-')
    assert 'Anonymous ICME Submission' in content
    reject=r'(?i)(?:/users/|@|github\.com/|maitvng|doanemily|hoangan269|nthkhanh|aajayagh|ntbaoheyhey|vyonle|hngnguynqucc|gianghuongtruong|codex/|sc203|[0-9a-f]{40})'
    assert not re.search(reject,details+content), 'Identifying string'
    log=(tmp/(name+'.log')).read_text(errors='replace')
    assert not re.search(r'Overfull \\[hv]box|undefined references|Citation .* undefined|multiply defined',log,re.I)
    return dict(pages=n,fonts=len(fonts),sha256=hashlib.sha256((tmp/pdf).read_bytes()).hexdigest())


def agreement_package(generated, supplement):
    """Check the complete R36 panel before adding its two CSVs to an anonymous ZIP."""
    for suffix,count in (('absolute',7),('effects',6),('matched',3),('agreement',2)):
        stem='r36_'+suffix
        assert supplement.count(r'\datarows{'+stem+'}')==1, stem
        assert len((generated/(stem+'.tex')).read_text().splitlines())==count, stem
    assert all(r'\scAgreement'+k in supplement for k in
               ('Both','Added','Neither','Higher','Reversed','Boundary','Bound','Pairs'))
    with (generated/'r36_policies.csv').open(newline='') as stream:
        policies=list(csv.DictReader(stream))
    roles={r['system']:r['role'] for r in policies}
    assert len(roles)==len(policies)==213
    assert {n:v for n,v in roles.items() if v!='historical'}=={
        'uniform36':'ablation','agree36':'candidate'}
    assert {'A0','M0','free29','mean35','linear35','share35'}<=roles.keys()
    with (generated/'r36_diagnostics.csv').open(newline='') as stream:
        diag=list(csv.DictReader(stream))
    assert len(diag)==6 and {(r['comparator'],r['metric']) for r in diag}=={
        (control,metric) for control in ('uniform36','free29')
        for metric in ('nrmse','width','peak_change')}
    return {'r36_policies.csv','r36_diagnostics.csv'}


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--through',choices=['r10','r11','r12','r13','r14','r15','r16','r17','r18','r20','r21','r23','r33'],required=True)
    p.add_argument('--followups-through',choices=[key for key in FOLLOWUPS if key])
    p.add_argument('--tag',required=True)
    p.add_argument('--isolated',action='store_true',
                   help='Run TeX with a new home, a minimal environment and file recording.')
    p.add_argument('--tex',type=Path,default=PAPER/'tex')
    args=p.parse_args()
    check()
    assert re.fullmatch('[a-zA-Z0-9-]+',args.tag)
    tex=args.tex.resolve()
    tmp=PAPER/args.tag
    if tmp.exists() or tmp.is_symlink():
        raise FileExistsError('Select a fresh build tag')
    deps={'ieeeconf.cls':'sps-pin-ieeeconf.cls','IEEEtran.cls':'ctan-ieeetran','comment.sty':'comment-sty','IEEEtran.bst':'ctan-bst'}
    with (DOC.parent/'source_checks.csv').open() as f:
        registry={r['id']:r['sha256'] for r in csv.DictReader(f)}
    for name,key in deps.items():
        assert hashlib.sha256((tex/name).read_bytes()).hexdigest()==registry[key], name
    extra=['--followups-through',args.followups_through] if args.followups_through else []
    subprocess.run([sys.executable,'-B','-S','-m','scripts.v38.make_tables','--through',args.through,*extra,'--check'],
                   cwd=ROOT,check=True)
    tmp.mkdir(mode=0o700)
    for f in ('main.tex','references.bib','supplement.tex'):
        shutil.copyfile(DOC/f,tmp/f)
    shutil.copytree(DOC/'generated',tmp/'generated')
    env=dict(os.environ,TEXMFHOME=str(tex),TEXINPUTS=str(tex)+':',BSTINPUTS=str(tex)+':',
             SOURCE_DATE_EPOCH='1797307200',FORCE_SOURCE_DATE='1')
    if args.isolated:
        home=tmp/'empty-home'
        home.mkdir(mode=0o700)
        # Keep the system TeX installation. Drop user trees, profiles, remote
        # credentials and the caller's TeX configuration from child environments.
        env={key:env[key] for key in ('PATH','TEXMFHOME','TEXINPUTS','BSTINPUTS',
                                        'SOURCE_DATE_EPOCH','FORCE_SOURCE_DATE')}
        env.update(HOME=str(home),TMPDIR=str(home),BIBINPUTS='.',LC_ALL='C',TZ='UTC',
                   TEXMFVAR=str(home/'var'),TEXMFCONFIG=str(home/'config'),TEXMFCACHE=str(home/'var'))
    stats={}
    for name in ('main','supplement'):
        check()
        latex=['pdflatex','-no-shell-escape','-interaction=nonstopmode','-halt-on-error',name+'.tex']
        if args.isolated:
            latex.insert(1,'-recorder')
        run(tmp,env,*latex)
        if name=='main':
            run(tmp,env,'bibtex',name)
            run(tmp,env,*latex)
        run(tmp,env,*latex)
        for _ in range(3):
            before=(tmp/(name+'.aux')).read_bytes()
            run(tmp,env,*latex)
            if before==(tmp/(name+'.aux')).read_bytes():
                break
        else:
            raise ValueError('Unstable TeX references or line numbering')
        # Regular papers have a six-page cap. Supplemental files have a combined ZIP size limit.
        stats[name]=pdf_check(tmp,env,name,6 if name=='main' else None)
    target=tmp/'supplement.zip'
    # The allowlist below also checks diagnostics whose filenames do not end in _policies.
    paths=[tmp/'supplement.pdf',*sorted((tmp/'generated').glob('*.csv'))]
    allowed={name+'_policies.csv' for name in 'UDMQ'}|{'supplement.pdf'}
    if int(args.through[1:])>=11:
        allowed.add('W_policies.csv')
        assert 'r11_matched' in (tmp/'main.tex').read_text()
        assert 'r11_controls' in (tmp/'supplement.tex').read_text()
    if int(args.through[1:])>=12:
        assert 'scJPlanned' in (tmp/'main.tex').read_text()
        assert 'scJMassMax' in (tmp/'supplement.tex').read_text()
        assert not list((tmp/'generated').glob('r12_*'))
    if int(args.through[1:])>=13:
        allowed.add('Y_policies.csv')
        assert 'r13_matched' in (tmp/'main.tex').read_text()
        assert 'r13_controls' in (tmp/'supplement.tex').read_text()
        assert 'r13_fad' in (tmp/'supplement.tex').read_text()
    if int(args.through[1:])>=14:
        assert 'r14_geometry' in (tmp/'supplement.tex').read_text()
        assert 'r14_support' in (tmp/'supplement.tex').read_text()
        assert 'r14_effects' in (tmp/'supplement.tex').read_text()
    for round_id,prefix in [('r15','V'),('r16','L'),('r17','C'),('r18','H'),('r20','T'),('r21','P')]:
        if int(args.through[1:])>=int(round_id[1:]):
            allowed.add(prefix+'_policies.csv')
            primary='r15_stereo' if round_id=='r15' else round_id+'_matched'
            assert primary in (tmp/'main.tex').read_text()
            if round_id=='r15':
                assert 'r15_matched' in (tmp/'supplement.tex').read_text()
                assert 'r15_absolute' in (tmp/'supplement.tex').read_text()
            if round_id=='r16':
                for file in ('r16_attributes','r16_detail','r19_concentration'):
                    assert file in (tmp/'supplement.tex').read_text()
            if round_id=='r17':
                for file in ('r17_spatial','r17_costs','r17_components','r17_attribution','r17_width'):
                    assert file in (tmp/'supplement.tex').read_text()
            if round_id=='r20':
                assert 'r24_within' in (tmp/'supplement.tex').read_text()
                assert 'r25_input' in (tmp/'supplement.tex').read_text()
                assert 'r27_projection' in (tmp/'supplement.tex').read_text()
                allowed.update(('Input_policies.csv','Projection_policies.csv'))
            if round_id=='r21':
                allowed.update(('Waveform_policies.csv','Switch_policies.csv'))
                assert 'closing_matched' in (tmp/'main.tex').read_text()
                for file in ('r21_scaling','r21_interaction','r26_absolute','r26_effects','r26_matched','r28_switch'):
                    assert file in (tmp/'supplement.tex').read_text()
            if round_id in ('r18','r20','r21'):
                for file in (round_id+'_costs',round_id+'_absolute'):
                    assert file in (tmp/'supplement.tex').read_text()
            assert round_id+'_controls' in (tmp/'supplement.tex').read_text()
            assert round_id+'_sensitivity' in (tmp/'supplement.tex').read_text()
    if int(args.through[1:])>=23:
        allowed.add('Shape_policies.csv')
        assert 'r23_matched' in (tmp/'main.tex').read_text()
        assert all(k in (tmp/'supplement.tex').read_text() for k in ('r23_absolute','r23_effects'))
    if args.through=='r33':
        supplement = (tmp/'supplement.tex').read_text()
        assert r'\datarows{r33_rematch}' in supplement and r'\scRematchOutside' in supplement
        assert r'\scRematchReversals' in (tmp/'main.tex').read_text()
        assert len((tmp/'generated/r33_rematch.tex').read_text().splitlines())==4
    if 'r29' in FOLLOWUPS[args.followups_through]:
        assert args.through=='r33'
        allowed.add('r29_policies.csv')
        assert all(r'\datarows{r29_'+k+'}' in supplement for k in ('absolute','effects','matched'))
        assert r'\scBandBound' in (tmp/'main.tex').read_text()
    if 'r31' in FOLLOWUPS[args.followups_through]:
        allowed.update(('r30_projection.csv','r31_policies.csv'))
        for f,lines in [('r30_summary',3),('r30_focus',6),('r31_absolute',8),
                        ('r31_effects',7),('r31_matched',3)]:
            assert r'\datarows{'+f+'}' in supplement
            assert len((tmp/'generated'/(f+'.tex')).read_text().splitlines())==lines
        main = (tmp/'main.tex').read_text()
        assert r'\scCommonControls' in main and r'\scSignedGap' in main
    if 'r32' in FOLLOWUPS[args.followups_through]:
        allowed.update(('r32_policies.csv','r32_diagnostics.csv'))
        for suffix,lines in [('absolute',8),('effects',7),('matched',3),('phase',3)]:
            stem='r32_'+suffix
            assert r'\datarows{'+stem+'}' in supplement
            assert len((tmp/'generated'/(stem+'.tex')).read_text().splitlines())==lines
        assert len((tmp/'generated/r32_diagnostics.csv').read_text().splitlines())==16
        assert len((tmp/'generated/r32_policies.csv').read_text().splitlines())==206
        assert r'\scFullEligible' in main and r'\scFullEligible' in supplement
        assert 'with positive adjusted lower bounds failed at least one criterion' not in main
        assert r'None of those \scFullAbsolute' not in supplement
    if 'r34' in FOLLOWUPS[args.followups_through]:
        allowed.update(('r34_policies.csv','r34_diagnostics.csv'))
        for suffix,lines in [('absolute',8),('effects',7),('matched',3),('moments',3)]:
            stem='r34_'+suffix
            assert supplement.count(r'\datarows{'+stem+'}')==1
            assert len((tmp/'generated'/(stem+'.tex')).read_text().splitlines())==lines
        assert len((tmp/'generated/r34_diagnostics.csv').read_text().splitlines())==13
        assert len((tmp/'generated/r34_policies.csv').read_text().splitlines())==209
        assert r'\scMomentGap' in main and r'\scMomentBound' in supplement
        assert 'We have yet to evaluate' not in main and 'still under evaluation' not in supplement
    if 'r35' in FOLLOWUPS[args.followups_through]:
        allowed.update(('r35_policies.csv','r35_diagnostics.csv'))
        for suffix,lines in [('absolute',8),('effects',7),('matched',3),('balance',3)]:
            stem='r35_'+suffix
            assert supplement.count(r'\datarows{'+stem+'}')==1
            assert len((tmp/'generated'/(stem+'.tex')).read_text().splitlines())==lines
        assert len((tmp/'generated/r35_diagnostics.csv').read_text().splitlines())==10
        assert len((tmp/'generated/r35_policies.csv').read_text().splitlines())==212
        assert all(r'\scBalance'+k in supplement for k in
                   ('Both','Added','Neither','Higher','Reversed','Boundary','Bound'))
    if 'r36' in FOLLOWUPS[args.followups_through]:
        allowed.update(agreement_package(tmp/'generated',supplement))
    assert {p.name for p in paths}==allowed
    with zipfile.ZipFile(target,'x') as z:
        for f in paths:
            assert f.name in allowed
            if f.suffix=='.csv':
                assert not re.search(r'https?://|@|/Users/|[0-9a-f]{40}',f.read_text())
            entry=zipfile.ZipInfo(f.name,(2026,12,15,0,0,0))
            z.writestr(entry,f.read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(target) as z:
        assert z.testzip() is None and target.stat().st_size<=20_000_000
    stats['zip_bytes']=target.stat().st_size
    stats['zip_sha256']=hashlib.sha256(target.read_bytes()).hexdigest()
    check()
    with (tmp/'checks.json').open('x') as stream:
        json.dump(stats,stream,indent=2)
    print(tmp.name,stats)


if __name__=='__main__':
    main()
