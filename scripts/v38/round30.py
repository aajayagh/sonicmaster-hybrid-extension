"""Verify a two-stage lock before packaging the diagnostic. Never consume a partial panel."""
import math
import subprocess
import sys

from scripts.v37.remote import now
from . import r30_lock as design, screen_offline as offline
from . import round21,round23,round26,round29
from .common import D,ROOT,check,digest,git,read,save
from .dispatch import encode,sha
from .eligibility import trace
from .history29 import index

NAME='r30'
OWNER,REF,SLUG=design.OWNER,design.REF,design.SLUG
PROOF='cb991fb51b38f6037dd11be0c917677d7ea69f31cff7de2b1355c742034635bf'
RUN,LOCAL,CODE=design.RUN,design.LOCAL,design.CODE
PKG=LOCAL/'packages'/SLUG
OUT=LOCAL/'collected'
PIN=LOCAL/'pins.json'
TICKET=LOCAL/'intent.json'
ACK=LOCAL/'ack.json'
BIND=RUN/'bindings.json'
VERIFIED=design.earlier.VERIFIED
check_record=design.earlier.check_record
inspect_store=design.earlier.inspect_store
verify_sources=design.verify_design
dependency_files=design.fixed_files
PAIR=('pq','ssim')


def revision(path):
    return git('log','-1','--format=%H','--',str(path.relative_to(ROOT)))


def committed(path,tip):
    h=design.tracked(path)
    rev=revision(path)
    assert len(rev)==40
    relative=str(path.relative_to(ROOT))
    assert git('rev-parse',tip+':'+relative)==git('hash-object',str(path)),relative
    subprocess.run(['git','merge-base','--is-ancestor',rev,tip],check=True)
    return h


def inputs(cfg,tip):
    """Complete the provenance check for *all* studies before opening any per-clip table."""
    assert committed(RUN/'protocol.json',tip)==PROOF
    assert committed(D/'SELF_REVIEW_R30_DESIGN.md',tip)
    assert set(cfg['registrations'])==set(design.TAGS)
    for tag in ('r23','r29'):
        root=RUN.parent/tag
        assert all((root/name).is_file() for name in ('result.json','receipts.json'))
        assert (D/('SELF_REVIEW_'+tag.upper()+'.md')).is_file()
    for tag,items in {**cfg['studies_parent'],**cfg['history']}.items():
        for key,h in items.items():
            assert committed(RUN.parent/tag/(key+'.json'),tip)==h
    parent={}
    reviews={}
    for tag in design.TAGS:
        root=RUN.parent/tag
        entry={k:committed(root/(k+'.json'),tip) for k in ('protocol','result','receipts')}
        assert cfg['registrations'][tag]==entry['protocol']
        reviews[tag]=committed(D/('SELF_REVIEW_'+tag.upper()+'.md'),tip)
        rec=read(root/'receipts.json')
        result=read(root/'result.json')
        assert rec['protocol']==result['protocol']==entry['protocol']
        assert rec['protocol_commit']==revision(root/'protocol.json')
        assert rec['jobs'][-1]['proof']['payload']==entry['result']
        assert rec['jobs'][-1]['proof']['weights']==cfg['weights']
        assert result['technical']['passed'] is True
        tech=result['technical']
        assert tech.get('weights',tech.get('resamples_sha256'))==cfg['weights']
        assert result['version']==tag and list(result['matched'])==cfg['studies'][tag]['candidates']
        assert (result['sources'],result['clips'],result['draws'],result['seed'])==(80,560,10000,42)
        trace(tag)
        parent[tag]=entry
    return parent,reviews


def order(ids):
    assert len(ids)==560 and ids==sorted(set(ids))
    sources=sorted({s.rsplit('_',1)[0] for s in ids})
    assert len(sources)==80 and ids==[s+'_deg'+str(i) for s in sources for i in range(1,8)]
    return sources


def columns(path,arms,ids,entry,receipt,role):
    proof=read(path/'proof.json')
    assert proof['protocol']==entry['protocol'] and proof['role']==role
    assert proof['clips']==560 and proof['sources']==80
    job,=[v for v in receipt['jobs'] if v['proof']==proof]
    assert job['remote']==read(path/'remote.json') and job['remote']['version']==1
    assert job['remote']['private'] and not job['remote']['gpu'] and not job['remote']['internet']
    expected={'pq.json','spectral.json','embeddings.npz'}
    if 'project29' in arms:
        expected.add('spatial.json')
    assert set(proof['payload'])==expected
    assert all(digest(path/key)==h for key,h in proof['payload'].items())
    assert digest(path/'exports.json')==proof['exports']
    pq,sp=read(path/'pq.json'),read(path/'spectral.json')
    assert pq['ids']==ids==sorted(sp) and set(pq['scores'])==set(arms)
    assert all(set(sp[i])==set(arms) for i in ids)
    picked={}
    for arm in arms:
        item=dict(pq=pq['scores'][arm],ssim=[sp[i][arm]['ssim'] for i in ids])
        assert all(len(arr)==560 and all(type(v) in (float,int) and math.isfinite(v)
                                       for v in arr) for arr in item.values())
        picked[arm]=item
    return picked,dict(proof=sha(encode(proof)),exports=proof['exports'],
                       pq=proof['payload']['pq.json'],ssim=proof['payload']['spectral.json'])


def additions(tag,entry,ids):
    root=RUN.parent/tag
    assert digest(root/'receipts.json')==entry['receipts'] and digest(root/'protocol.json')==entry['protocol']
    receipt=read(root/'receipts.json')
    assert receipt['protocol']==entry['protocol']
    arms=read(root/'protocol.json')['renders']
    blocks,provenance={},{}
    if tag in ('r21','r23'):
        study={'r21':round21,'r23':round23}[tag]
        tasks=[(arm,study.collected(arm),[arm]) for arm in arms]
    else:
        study={'r26':round26,'r29':round29}[tag]
        tasks=[('render',study.paths('render')[-1],arms)]
    for role,path,names in tasks:
        vals,record=columns(path,names,ids,entry,receipt,role)
        assert not set(blocks)&set(vals)
        blocks.update(vals)
        provenance[role]=record
    assert set(blocks)==set(arms)
    return blocks,provenance


def package_data(cfg,tip):
    parent,reviews=inputs(cfg,tip)
    ids=index()
    order(ids)
    assert sha(encode(ids))==cfg['order']
    new,records,means={},{},{}
    for tag in design.TAGS:
        entry=parent[tag]
        if tag!='r28':
            columns_,records[tag]=additions(tag,entry,ids)
            assert not set(columns_)&set(new)
            new.update(columns_)
        for arm,point in read(RUN.parent/tag/'result.json')['systems'].items():
            pair={k:point[k] for k in PAIR}
            assert all(type(v) in (float,int) and math.isfinite(v) for v in pair.values())
            if arm in means:
                assert all(abs(means[arm][k]-pair[k])<=cfg['tolerances'][k] for k in PAIR)
            else:
                means[arm]=pair
    assert sorted(new)==cfg['extra_outputs'] and sorted(means)==cfg['universe']
    assert len(new)==16 and len(means)==198
    extra=encode(dict(new=new,means=means,order=cfg['order'],parents=parent))
    assert not any(encode(s) in extra for s in ids+order(ids))
    binding=dict(protocol=PROOF,design_revision=revision(RUN/'protocol.json'),parent=parent,reviews=reviews,
                 order=cfg['order'],weights=cfg['weights'],sources=records,extra=sha(extra),size=len(extra))
    return binding,extra


def bind():
    check()
    assert not BIND.exists() and not LOCAL.exists()
    tip=git('ls-remote','origin','refs/heads/codex/v5-plan').split()[0]
    assert tip==git('rev-parse','HEAD')
    cfg=read(RUN/'protocol.json')
    verify_sources(cfg)
    lock,_=package_data(cfg,tip)
    save(BIND,dict(**lock,registered_vn=now()))
    print('R30 numerical attachment bound. Commit before packaging.',digest(BIND))


def bound_files(remote=False):
    check()
    tip=git('ls-remote','origin','refs/heads/codex/v5-plan').split()[0] if remote else 'HEAD'
    committed(BIND,tip)
    proof=read(BIND)
    cfg=read(RUN/'protocol.json')
    expected,extra=package_data(cfg,tip)
    assert proof==dict(**expected,registered_vn=proof['registered_vn'])
    assert cfg['registered_vn']<=proof['registered_vn']
    return {'bindings.json':BIND.read_bytes(),'extra.json':extra}


def before_lease(api,current):
    assert REF not in current and not any(p.exists() for p in (TICKET,ACK,OUT))
    round21.verify_unassigned(api,dict(ref=REF,owner=OWNER,slug=SLUG))
    check_record(inspect_store(api))


if __name__=='__main__':
    if sys.argv[1:] == ['bind']:
        bind()
    else:
        offline.main(sys.modules[__name__])
