"""Cross-check two frozen packages by order and byte identity, without executing either worker."""
import json

from . import screen04_dispatch as first, screen06_dispatch as second
from .audit import hold,require
from .common import check,read,digest
from .dispatch import encode,sha


def verified(module):
    spec=read(module.RUN/'protocol.json')
    record=read(module.RUN/'receipt.json')
    result=read(module.RUN/'result.json')
    pin=module.audit()
    files=module.unpack((module.PKG/'kernel.py').read_bytes())
    require(record['remote']['sha256']==pin['kernel'] and
            record['proof']['payload']==digest(module.RUN/'result.json'),'mismatched source')
    require(result['protocol']==module.PROOF==digest(module.RUN/'protocol.json') and
            result['passed'] and not result['performance_scored'],'not a passed decision replay')
    require(spec['payload']=={k:sha(v) for k,v in files.items() if k not in ('binding.json','screen.json')},
            'input mismatch')
    return files,result,dict(protocol=module.PROOF,kernel=pin['kernel'],result=record['proof']['payload'])


def compare(left,right):
    original=json.loads(left['roster04.json'])
    rows=json.loads(right['roster06.json'])
    ids=[r['id'] for r in rows]
    require(len(original)==len(rows)==len(set(ids))==560 and ids==sorted(ids),'roster size')
    for a,b in zip(original,rows,strict=True):
        require(a[0]==b['id']+'_input.flac' and a[1]==b['x_sha'] and a[3]==b['s_sha'],'pair or order')
    bindings={}
    for k in ('settings.json','models.json','scripts/v38/frozen_routes.py'):
        require(left[k]==right[k],'rules or trees')
        bindings[k]=sha(left[k])
    reference=json.loads(left['reference04.json'])
    require(encode(dict(u=reference['u'],p0=reference['risk']['R0'],p1=reference['risk']['R1']))
            ==right['conditioning.json'],'activation references')
    six=json.loads(right['archived06.json'])
    require(len(six)==560 and all(len(v)==6 for v in six),'column domain')
    require(encode(dict(d=[v[2] for v in six],change=[v[5] for v in six]))==left['local04.json'],
            'column projection')
    return dict(rows=len(rows),ordered_X_S=sha(encode([[v['id'],v['x_sha'],v['s_sha']] for v in rows])),
                shared=bindings,conditioning=sha(right['conditioning.json']),local=sha(left['local04.json']))


def inspect():
    check()
    a,_,one=verified(first)
    b,r,two=verified(second)
    require(r['local_rules']==133 and not r['mismatches'] and r['max_abs']==[0.]*6,'not exact')
    return dict(screen04=one,screen06=two,identity=compare(a,b),new_executions=0,
                scope='Historical package equivalence only. No joint execution or performance inference.')


if __name__=='__main__':
    value=inspect()
    hold(second.RUN/'bindings.json',encode(value))
    print('Matched shared inputs',value['identity']['rows'],digest(second.RUN/'bindings.json'))
