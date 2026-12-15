"""Bind R16 error scalars and omission records with ordinal, within-tag source IDs only."""
from pathlib import Path
import json
import subprocess

from scripts.v37.build_recovery import stats
from . import round16 as base
from .common import R,ROOT,read,digest
from .dispatch import encode,sha

SYSTEMS=['A0','M0','paired','g100k5',*base.RENDERS]


def tables():
    config=read(base.RUN/'protocol.json')
    result=read(base.RUN/'result.json')
    rec=read(base.RUN/'receipts.json')
    assert result['technical']['passed'] and result['decision']['eligible']==[]
    assert result['protocol']==rec['protocol']==base.PROOF
    assert rec['jobs'][-1]['proof']['payload']==digest(base.RUN/'result.json')
    original=R/'c3b/spectral.json'
    assert digest(original)==config['data']['inputs']['c3b/spectral.json']
    full=read(original)
    ids=sorted(full)
    assert len(ids)==560
    lookup={name:[full[sid][field]['guard_errors'] for sid in ids] for name,field in
            [('X','input'),('A0','A0'),('M0',config['model']['arm'])]}
    for module,keys in [(base.previous,['paired']),(base.views,['g100k5']),(base,base.RENDERS)]:
        receipt=read(module.RUN/'receipts.json')
        if module is not base:
            assert digest(module.RUN/'receipts.json')==read(R.parent/'r17/protocol.json')['inputs'][module.RUN.name+'_receipts']
        for name in keys:
            path=module.collected(name)/'spectral.json'
            card,=[j for j in receipt['jobs'] if j['proof']['role']==name]
            assert digest(path)==card['proof']['payload']['spectral.json']
            source=read(path)
            assert sorted(source)==ids and all(list(row)==[name] for row in source.values())
            lookup[name]=[source[sid][name]['guard_errors'] for sid in ids]
    assert list(lookup)==['X',*SYSTEMS]
    source_ids=[sid.rsplit('_',1)[0] for sid in ids]
    assert len(set(source_ids))==80
    signal=read(base.RUN/'influence.json')
    assert signal['result']==digest(base.RUN/'result.json') and len(signal['flips'])==1
    marked=signal['flips'][0]['source']
    cohorts={}
    for tag,reference in result['guards']['A0'].items():
        order=sorted(reference['leave_source_out'])
        take=[i for i,r in enumerate(lookup['A0']) if tag in r]
        assert (len(take),len(order))==(reference['n'],reference['sources'])
        assert set(order)=={source_ids[i] for i in take}
        index=[order.index(source_ids[i]) for i in take]
        errors={k:[values[i][tag] for i in take] for k,values in lookup.items()}
        def old(arm):
            item=result['guards'][arm][tag]
            assert item['eligible'] and not item['undefined'] and not item['loo_undefined']
            return [item['guard'],*[item['leave_source_out'][s] for s in order]]
        names=list(result['systems']) if tag=='clip' else SYSTEMS
        cohorts[tag]=dict(index=index,errors=errors,archive={k:old(k) for k in names},
                          marked=order.index(marked) if tag=='clip' else None)
    blob=encode(cohorts)
    assert all(encode(key) not in blob for key in (*ids,*set(source_ids)))
    return blob


def payload():
    files=stats()
    files['errors19.json']=tables()
    for name in ('scripts/v36/summarize_scores.py','scripts/v38/worker19.py'):
        files[name]=Path(name).read_bytes()
    for p,b in files.items():
        if p.endswith('.py'):
            compile(b,p,'exec')
    return files
