"""T0/T1/T7. Validate the original scored outputs and replay statistics on Kaggle CPU."""
from pathlib import Path
from collections import Counter
from zipfile import ZipFile
import sys, json, hashlib,csv,io,base64,zlib
import numpy as np
from threadpoolctl import threadpool_limits
from scripts.extension import v5_c3c_harm as harm, v5_c3d_controls_kaggle as ctrl
from scripts.v37.paired import paired,guard
from scripts.v36.summarize_scores import REVERB,GUARDS

IN=Path('/kaggle/input')
OUT=Path('/kaggle/working')
M0='c4_v3_learned_gamma1'
def read(p):return json.loads(p.read_bytes())
def save(p,x):
    p.parent.mkdir(exist_ok=True,parents=True)
    p.write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')
def checkfinite(x):
    if isinstance(x,float):assert np.isfinite(x)
    if isinstance(x,dict):
        for a in x.values():checkfinite(a)
    if isinstance(x,list):
        for a in x:checkfinite(a)
def controls():
    ids=sorted(r['sample_id'] for r in read(Path('registry.json'))['val_manifest.csv']['rows'])
    assert len(set(ids))==len(ids)==560
    arm=next(m for m in read(Path('release.json'))['checkpoints'] if m['arm']=='c4_v3_learned')
    cases=[]
    receipts={}
    for i in (1,2):
        slug=f'sc203-v5-c3d-r04-controls-{i}-v2'
        p,=[x for x in IN.rglob('contract.json') if slug in x.parts]
        contract=read(p)
        expected=ids[(i-1)*280:i*280]
        assert contract['ids']==expected and contract['arms']==list(ctrl.ARMS)
        assert contract['checkpoint_sha256']==arm['sha256']
        assert contract['protocol_sha256']==harm.digest(Path('registry.json'))
        assert contract['implementation_sha256']==harm.digest(ctrl.CONTROL_FILE)
        assert contract['audiobox_sha256']==read(Path('assets.json'))['audiobox_checkpoint.pt']['sha256']
        z=p.with_name('cases.zip')
        receipts[slug]={k:v for k,v in contract.items() if k.endswith('sha256')}
        receipts[slug].update(contract_sha256=harm.digest(p),cases_sha256=harm.digest(z))
        with ZipFile(z) as f:
            assert sorted(f.namelist())==sorted(k+'.json' for k in expected)
            for sid in expected:
                c=json.loads(f.read(sid+'.json'))
                checkfinite(c)
                assert c['sample_id']==sid and c['source_id']==sid.rsplit('_',1)[0]
                assert c['identity_max_abs']<=2e-6 and c['ola_max_abs']<=2e-6
                assert set(c['routing'])=={'111',*ctrl.ARMS}
                assert set(c['controls'])=={'111','input','A0',*ctrl.ARMS}
                assert c['donors']=={'shuffle'+k:d[sid] for k,d in contract['donors'].items()}
                assert all(d in ids and d.split('_')[0]!=c['source_id'] for d in c['donors'].values())
                cases.append(c)
    assert set(Counter(c['source_id'] for c in cases).values())=={7}
    ctrl.FOLDER=OUT/'c3d_controls'
    ctrl.aggregate(cases)
    save(ctrl.FOLDER/'validation.json',dict(contracts=receipts,source_count=80,ids=560,
        ola_max_abs=max(c['ola_max_abs'] for c in cases),draws=10000,seed=42,all_finite=True))
def baseline():
    p,=IN.rglob('pq.json')
    harm.ROOT=p.parent
    prior=read(p.with_name('summary.json'))
    assert harm.digest(p.with_name('summary.json'))==read(Path('pinned.json'))['summary.json']
    for name,digest in read(Path('pinned.json')).items():assert harm.digest(p.with_name(name))==digest
    registry=read(Path('registry.json'))
    payload={'artifacts/v36/val/c3b_registered.json':json.dumps(registry),
             'artifacts/10_extension/v5/clean_retrain/clean_splits.json':Path('split.json').read_text()}
    stub=base64.b64encode(zlib.compress(json.dumps(payload).encode())).decode()
    Path('registry_stub.py').write_text(f'base64.b64decode({stub!r})')
    sys.argv=['harm','--kernel','registry_stub.py','--out',str(OUT/'r01_replay')]
    harm.main()
    allrows={r['sample_id']:r for r in registry['val_manifest.csv']['rows']}
    pq=read(p)
    ids=pq['ids']
    assert sorted(allrows)==ids
    s=read(p.with_name('spectral.json'))
    with np.load(p.with_name('embeddings.npz'),allow_pickle=False) as z:
        assert list(z['ids'])==ids
        arms=['A0',M0]
        scores={a:{'pq':pq['scores'][a],**{k:[s[i][a][k] for i in ids] for k in ('ssim','kl1000')}} for a in arms}
        report=paired([allrows[i]['source_id'] for i in ids],scores,z['clean'],{a:z[a] for a in arms},[(M0,'A0')])
    for a in arms:
        for k,val in report['systems'][a].items():assert abs(val-prior['groups']['all']['systems'][a][k])<1e-6
    save(OUT/'baseline.json',report)
def b6():
    z,=IN.rglob('b6_measured.zip')
    prior=read(z.parent/'b6/summary.json')
    arms=['v3','b6_uniform','b6_ctf_local']
    assert prior['manifest_sha256']==harm.digest(Path('dev.json'))
    with ZipFile(z) as f:
        data={}
        def load(name):return np.load(io.BytesIO(f.read(name)),allow_pickle=False)
        with load('clean.npz') as c:ids=list(c['ids']);clean=c['clean']
        assert len(ids)==len(set(ids))==280
        arrays={}
        for a in ['input','A0',*arms]:
            raw=f.read(a+'/per_clip.csv')
            assert hashlib.sha256(raw).hexdigest()==prior['inputs'][a]['csv_sha256']
            data[a]=list(csv.DictReader(io.StringIO(raw.decode())))
            assert [r['sample_id'] for r in data[a]]==ids
            with load(a+'/embeddings.npz') as u:
                assert list(u['ids'])==ids
                arrays[a]=u['values']
        roster={r['sample_id']:str(r['source_id']) for r in read(Path('dev.json'))}
        assert {r['sample_id']:r['source_id'] for r in data['v3']}==roster
        sources=[roster[i] for i in ids]
        assert len(set(sources))==40
        out={'input_archive_sha256':harm.digest(z),'groups':{},'guards':{}}
        for group in ('all','reverb'):
            idx=[i for i,r in enumerate(data['v3']) if group=='all' or r['reverb_msd']]
            assert len(idx)==prior['groups'][group]['clips']
            scores={a:{m:[float(data[a][i][m]) for i in idx] for m in ('pq','ssim','kl1000')} for a in arms}
            report=paired([sources[i] for i in idx],scores,clean[idx],{a:arrays[a][idx] for a in arms},[('v3',a) for a in arms[1:]])
            for a in arms:
                for k,val in report['systems'][a].items():assert abs(val-prior['groups'][group]['systems'][a][k])<1e-6
            out['groups'][group]=report
        for a in arms:
            out['guards'][a]={}
            for k in GUARDS:
                idx=[i for i,r in enumerate(data['input']) if r[k]]
                out['guards'][a][k]=guard([sources[i] for i in idx],*[[float(data[t][i][k]) for i in idx] for t in ['input','A0',a]])
        save(OUT/'b6_paired.json',out)

if __name__=='__main__':
    with threadpool_limits(1):{'controls':controls,'baseline':baseline,'b6':b6}[sys.argv[1]]()
