"""Check completed OOF outputs before releasing each temporary reader."""
from .remote import check,CACHE,OWNER,PRIMARY,FOLD_READERS,authenticate,state,now,ROOT
from .pull import get
from .build_val import R
from scripts.extension.v5_c3_jobs import SPLIT_SHA,CROP_SHA,SPLIT
import json,hashlib,math,sys
from collections import Counter

def audit(i):
    slug='sc203-v37-fold'+str(i)+'-r1'
    path=CACHE/'pull'/slug
    receipt=json.loads((path/'receipt.json').read_text())
    fold=receipt['fold']
    train=set(fold['fit_sources'])
    held=set(fold['held_out_sources'])
    roster=json.loads((ROOT/SPLIT).read_text())
    assert receipt['split_sha256']==SPLIT_SHA and receipt['manifest_sha256']==CROP_SHA
    assert fold['fold']==i and len(train)==336 and len(held)==84 and train|held==set(roster['train_sources'])
    assert not train&held and not (train|held)&set(roster['val_sources'])
    assert len(fold['inner_validation_sources'])==48 and len(fold['inner_fit_sources'])==288
    assert set(fold['inner_fit_sources'])|set(fold['inner_validation_sources'])==train
    assert 6<=receipt['epoch']<=20 and receipt['clips']==588
    raw=(path/'clips.jsonl').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==receipt['output_sha256']
    rows=[json.loads(line) for line in raw.splitlines()]
    assert len(rows)==588 and {r['sample_id'] for r in rows}=={f'{s}_deg{k}' for s in held for k in range(1,8)}
    for r in rows:
        assert r['fold']==i and r['source_id']==r['sample_id'].split('_')[0]
        assert set(r['losses'])=={'111','A0'}
        assert {k:len(v) for k,v in r['features'].items()}=={'R0':2,'R1':28,'R2':3}
        assert all(math.isfinite(x) for x in [*r['losses'].values(),*[j for v in r['features'].values() for j in v]])
    target=R/'c3e/oof'/f'fold_{i}'
    target.mkdir(exist_ok=True,parents=True)
    for name in ['receipt.json','clips.jsonl']:
        if name=='clips.jsonl':continue # Per-row features remain inside the private workspace.
        p=target/name
        src=(path/name).read_bytes()
        if not p.exists():p.write_bytes(src)
        else:assert p.read_bytes()==src
    print('verified',slug,'588 unique rows, 84 sources, epoch',receipt['epoch'],'seconds',receipt['seconds'])
    return True

def main():
    check()
    api=authenticate(OWNER)
    complete=[]
    for i in (FOLD_READERS[OWNER] if OWNER!=PRIMARY else (0,1)):
        slug=f'sc203-v37-fold{i}-r1'
        st=state(api,OWNER+'/'+slug)
        print(now(),OWNER,slug,st,flush=True)
        if st!='COMPLETE':continue
        if not (CACHE/'pull'/slug/'receipt.json').is_file():
            get(api,slug,r'(^|/)(clips.jsonl|receipt.json|folds.json|trained.json)$')
        if audit(i):complete.append(i)
    if OWNER in FOLD_READERS and tuple(complete)==FOLD_READERS[OWNER]:
        print('READY_TO_REVOKE',OWNER)
    elif OWNER!=PRIMARY:sys.exit(2)
if __name__=='__main__':main()
