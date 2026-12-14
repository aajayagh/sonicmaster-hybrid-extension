"""Import only registered metric evidence from one completed private r05 notebook."""
from pathlib import Path
import json,hashlib,sys,re,csv
from .remote import OWNER,CACHE,check,authenticate,state
from .pull import get
from .build_val import R

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_bytes())
def archive(p,dest):
    dest.parent.mkdir(exist_ok=True,parents=True)
    if dest.exists():
        if sha(p)!=sha(dest):raise FileExistsError(dest)
    else:
        with dest.open('xb') as f:f.write(p.read_bytes())

def main(name):
    check()
    if OWNER!='maitvng':raise ValueError('Not the release owner')
    slug='sc203-v37-'+name
    core=name.rsplit('-r',1)[0]
    patterns={
        'm30':'(result|policy).json$','m31':'result.json$','m3fit':'linear.json$',
        'render0':r'parity0.json$|pcm16_0/pq.json$','render1':r'parity1.json$|pcm16_1/pq.json$',
        'export0':'panel0/receipt.json$','export1':'panel1/receipt.json$',
        'export2':r'panel2/(receipt|smoke|env_trace).json$','export3':'panel3/receipt.json$',
        'summary0':'c3b_A1_selection.json$','summary1':'env_result.json$|pareto.png$','summary2':'blind_result.json$',
        'mix0':'mix/receipt.json$','blind0':'blind/receipt.json$','oracle0':'oracle/(result.json|region.csv)$',
        'codec0':'(codec_parity.json|result.json|failed_parity.json|codec.csv)$','risk':'risk.json$|risk_coverage.csv$',
        'independent':'independent/result.json$','medley':'medley/result.json$','c5':'c5/result.json$',
        'teacher':'teacher/receipt.json$','long':'result.json$','listening-job0':'receipt.json$',
        'seedeval0':'seeds/result.json$','seed20261202':'receipt.json$','seed20261203':'receipt.json$'}
    pattern=patterns[core]
    api=authenticate(OWNER)
    receipt=load(CACHE/'receipts'/slug)
    assert receipt['ref']==OWNER+'/'+slug and sha(CACHE/'packages'/slug/'kernel.py')==receipt['job_sha']
    st=state(api,receipt['ref'])
    print(slug,st,flush=True)
    if st!='COMPLETE':return
    files=get(api,slug,pattern)
    assert files
    for p in files:
        d=load(p) if p.suffix=='.json' else {}
        if core.startswith('render'):
            if p.name=='pq.json':
                old=load(R/'c3b/pq.json')
                assert d['ids']==old['ids'] and all(len(v)==560 for v in d['scores'].values())
                print('PQ exact per clip',{a:v==old['scores'][a] for a,v in d['scores'].items()})
                continue
            assert d['protocol']==sha(R/'protocol_A1.json')
            assert set(d['records'])==set(load(R/'c3b/pq.json')['ids']) and len(d['arms'])==2
            for a,v in d['arms'].items():
                assert len(v['guard_delta'])==15 and all(x[a]['frames']==1320960 for x in d['records'].values())
                print(a,'guard max',max(map(abs,v['guard_delta'].values())),'mean PQ delta',v['mean_pq_delta'],'pass',v['passed'])
            dest=R/p.name
        elif core.startswith('summary'):
            if p.suffix=='.json':
                assert d['protocol']==sha(R/'protocol_A1.json') and d['sources']==80 and d['clips']==560
                assert d['groups']['all']['draws']==10000 and d['groups']['all']['seed']==42
                print('panel',list(d['groups']['all']['systems']),d.get('decision',d.get('warnings')))
            dest=R/p.name
        else:
            if core.startswith('export') and p.name=='receipt.json':assert d['protocol']==sha(R/'protocol_A1.json')
            if core=='teacher':assert len(d['rows'])==470
            if core=='independent':assert d['cohort']=='independent' and (d['sources'],d['clips'])==(60,420)
            if core=='risk':assert d.get('clips',2940)==2940
            dest=R/('c3e' if core=='risk' else core)/p.name
        archive(p,dest)
        print(dest.relative_to(R),sha(dest)[:12])
if __name__=='__main__':main(sys.argv[1])
