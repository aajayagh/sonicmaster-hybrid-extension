"""Prepare reader-free numerical evidence for a new study. No signal or model operations."""
from .common import R, digest, read, check
from .dispatch import encode, sha
from . import round16 as levels, round17 as crossed, round21 as power
from . import round25 as anchor, round26 as direct, round28 as switch
from .r25_inputs import select_blobs

BASE='b100k5'
INTERVAL='h100k5'
PARENTS=(BASE,INTERVAL)
ADDED=power.RENDERS+direct.ARMS+switch.POLICIES


def roster():
    cfg=read(power.RUN/'protocol.json')
    assert cfg['alternatives']==['balance21'] and digest(power.RUN/'protocol.json')==power.PROOF
    names=cfg['control_names']+cfg['alternatives']+['X',*direct.ARMS,*switch.POLICIES]
    assert len(set(names))==len(names)==190
    return names


def index():
    # Preserve the order of the R25 measurements, including recordings that share a credit.
    check()
    plan=read(anchor.FOLDER/'r25-index.json')
    assert digest(anchor.FOLDER/'r25-index.json')==read(anchor.VERIFIED)['manifest']
    ids=read(R/'c3b/pq.json')['ids']
    assert ids==sorted(set(ids)) and len(ids)==560 and sha(encode(ids))==plan['provenance']['source_order']
    return ids


def prior(records=None):
    check()
    ids=index()
    p=read(power.RUN/'result.json')
    w=read(direct.RUN/'result.json')
    s=read(switch.RUN/'result.json')
    assert p['technical']['resamples_sha256']==w['technical']['weights']==s['technical']['weights']
    points=dict(p['systems'],X=w['systems']['X'])
    for arms,study in ((direct.ARMS,w),(switch.POLICIES,s)):
        points.update({k:study['systems'][k] for k in arms})
    assert set(points)==set(roster())
    guard={k:{t:v['guard'] for t,v in p['guards'][k].items()} for k in ('A0','M0',*PARENTS)}
    values,parents,reports,blobs={},{},{},{}
    for key in (*power.RENDERS,*direct.ARMS,*PARENTS):
        if key in direct.ARMS:
            path=direct.paths('render')[-1]
            study=direct
        else:
            study=power if key in power.RENDERS else crossed if key==BASE else levels
            path=study.collected(key)
        proof=read(path/'proof.json')
        receipt=read(study.RUN/'receipts.json')
        assert proof['protocol']==receipt['protocol']==study.PROOF
        assert sum(entry['proof']==proof for entry in receipt['jobs'])==1
        assert all(digest(path/f)==h for f,h in proof['payload'].items())
        assert digest(path/'exports.json')==proof['exports']
        pq,sp=read(path/'pq.json'),read(path/'spectral.json')
        assert pq['ids']==ids==sorted(sp) and all(key in sp[i] for i in ids)
        assert len(pq['scores'][key])==len(ids)
        reports[key]=dict(payload=proof['payload'],exports=proof['exports'])
        if key in PARENTS:
            parents[key]=dict(kl1000=[sp[i][key]['kl1000'] for i in ids],err=[sp[i][key]['guard_errors'] for i in ids])
            blobs[key+'.bin']=select_blobs(path/'embeddings.npz',(key,))[key]
        else:
            values[key]=dict(pq=pq['scores'][key],ssim=[sp[i][key]['ssim'] for i in ids])
    assert len(values)==8 and set(parents)==set(PARENTS)
    evidence=dict(order=sha(encode(ids)),sources=reports,embeddings={k:sha(v) for k,v in blobs.items()},
                  points=sha(encode(points)),guards=sha(encode(guard)),extra=sha(encode(values)),
                  rows=sha(encode(parents)),r28=digest(switch.RUN/'result.json'))
    if records is not None:
        assert evidence==records
    return dict(values=values,parents=parents,order=evidence['order'],points=points,guards=guard),blobs,evidence
