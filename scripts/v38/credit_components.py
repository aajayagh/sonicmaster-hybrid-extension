"""Count linkage by credit on the permitted manifest. No audio or outcome access."""
from collections import Counter,defaultdict
from scripts.v37.remote import check
from .catalog_recheck import TARGET,recheck,validate_sources
from .common import D,read,save,digest
from .reference_credits import key,roster


def linked(credits,train,val):
    assert not train&val and set(credits)==train|val
    lookup=defaultdict(set)
    known=set()
    edges=defaultdict(set)
    for sid,rows in credits.items():
        for row in rows:
            assert key(row['name'])
            tokens=[('credit',key(row['name']))]
            if row['artist']:
                tokens.append(('catalog_id',str(int(row['artist']))))
            for token in tokens:
                lookup[token].add(sid)
                edges[sid].add(token)
                known.add(sid)
    out={}
    for kind in ('credit','catalog_id'):
        groups=[g for (k,_),g in lookup.items() if k==kind and val&g]
        out[kind]=dict(identified=len(val.intersection(set().union(*groups))),
                       tokens=len(groups),repeated_in_val=sum(len(g&val)>1 for g in groups),
                       train_match=len(val.intersection(set().union(*(g for g in groups if g&train)))))
    remaining=set(known)
    components=[]
    while remaining:
        todo={remaining.pop()}
        visited=set()
        while todo:
            node=todo.pop()
            visited.add(node)
            for token in edges[node]:
                todo.update(lookup[token]-visited)
        components.append(visited)
        remaining-=visited
    assert sum(len(c) for c in components)==len(known)
    out['joint']=dict(known=len(known),unknown_train=len(train-known),unknown_val=len(val-known),
                      val_per_component={str(k):v for k,v in sorted(Counter(len(c&val) for c in components if c&val).items())},
                      shared_components=sum(bool(c&train and c&val) for c in components),
                      train_linked_to_val=sum(len(c&train) for c in components if c&val),
                      val_linked_to_train=sum(len(c&val) for c in components if c&train))
    return out


def review():
    check()
    _,train,val=roster()
    validate_sources()
    groups=linked(recheck(return_credits=True),train,val)
    return dict(parent=digest(TARGET),split=read(TARGET)['split'],
                groups=groups,scope='Metadata only. A string or catalog ID denotes a link, not a verified common performer. Missing credits remain unresolved. No filtering or model scores.')


if __name__=='__main__':
    p=D/'credit_components.json'
    data=review()
    if not p.exists():
        save(p,data)
    assert read(p)==data
    print(data['groups'])
