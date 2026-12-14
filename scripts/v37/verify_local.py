"""Coordinator-only hash, file type, source roster and release checks. No modelling or scoring."""
import json,csv,hashlib
from pathlib import Path
from .remote import check,CACHE
from .build_val import R
from .inputs import receipt

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def verify():
    check()
    v=R.parents[1]
    c=v/'clean_retrain'
    lock=read(c/'public_release.json')
    assert sha(c/'clean_splits.json')==lock['split_sha256']
    for entry in lock['checkpoints']:
        f=c/entry['path']
        assert f.stat().st_size==entry['bytes']
        assert sha(f)==entry['sha256']==read(next(f.parent.glob('*training_receipt.json')))['checkpoint_sha256']
    assert read(R/'reference_receipt.json')==json.loads(receipt())
    assert len(read(R/'reference_receipt.json')['files'])==640
    assert len(read(R/'c3b/spectral.json'))==len(read(R/'c3b/pq.json')['ids'])==560
    controls=R.parent/'r04/c3d_controls'
    rows=list(csv.DictReader((controls/'controls.csv').open()))
    assert len(rows)==len(set((r['sample_id'],r['arm']) for r in rows))==4480
    assert len({r['sample_id'] for r in rows})==560 and len({r['source_id'] for r in rows})==80
    assert read(controls/'control_summary.json')['identity_max_abs']<=2e-6
    assert read(R/'r01_replay/protocol.json')['verified_guards']==45
    for d in (read(R/'baseline.json'),*read(R/'b6/b6_paired.json')['groups'].values()):
        assert d['draws']==10000 and d['seed']==42
    ext=R/'external'
    assert len({r['sha256'] for r in read(ext/'ir_receipt.json')['files']})==49
    maestro=read(ext/'maestro_manifest.json')['rows']
    assert len(maestro)==len({r['source_id'] for r in maestro})==len({r['clip_sha256'] for r in maestro})==110
    for name,role,k in [('corruptions','confirm',7),('c5','C5',1)]:
        ids={r['source_id'] for r in maestro if r['role']==role}
        wanted={f'{s}_deg{i}' for s in ids for i in range(1,8)} if k==7 else ids
        rec=read(ext/(name+'.json'))['rows']
        assert {r['sample_id'] for r in rec}==wanted and len(rec)==len(ids)*k
        assert {r['source_id'] for r in rec}==ids
    for p in (CACHE/'receipts').iterdir():
        meta=read(p)
        if not meta['ref'].endswith('/'+p.name):raise ValueError(p.name)
        folder=CACHE/'packages'/p.name
        assert sha(folder/'kernel.py')==meta['job_sha'] and read(folder/'kernel-metadata.json')['is_private'] is True
    for p in R.rglob('*'):
        if p.is_file() and p.suffix not in ('.md','.json','.csv','.png'):raise ValueError(p.name)
    print('Verified release, references, C3b, B6, 4480 controls, external rosters and private job hashes')
if __name__=='__main__':verify()
