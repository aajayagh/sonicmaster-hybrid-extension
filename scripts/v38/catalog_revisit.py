"""Audit a bounded second metadata search. No requests, audio, licenses or evaluation decisions."""
import csv
import hashlib
import json

from scripts.v37.remote import check
from .catalog_recheck import CACHE, REV, SOURCE, recheck
from .common import D, digest, read
from .reference_credits import MANIFEST, key, roster, valid

DATES=('2017-06-22','2017-06-27','2017-07-02','2017-07-07','2019-02-02',
       '2019-03-04','2019-03-09','2019-03-14','2019-03-19','2019-05-03','2022-04-07')


def review():
    check()
    titles,train,val=roster()
    existing=recheck(return_credits=True)
    missing={k for k,credits in existing.items() if not credits}
    assert len(missing)==6 and len(missing&train)==4 and len(missing&val)==2
    duration={}
    with MANIFEST.open() as f:
        for r in csv.DictReader(f):
            sid=r['source_id']
            if sid in missing:
                seconds=float(r['duration'])
                assert duration.setdefault(sid,seconds)==seconds
    assert set(duration)==missing
    root=CACHE/'revisit'
    source=read(SOURCE/'maxcaps-source')
    assert source['sha']==REV
    paths={r['rfilename'] for r in source['siblings']}
    hashes={}
    def file(name):
        path=root/name
        assert not path.is_symlink() and path.parent==root and path.is_file()
        hashes[name]=digest(path)
        return path
    overlap=set()
    counts={}
    for day in DATES:
        name=day+'.jsonl'
        assert name in paths and not (CACHE/'maxcaps'/name).exists()
        ids=[str(json.loads(row)['id']) for row in file(name).read_bytes().splitlines() if row.strip()]
        assert ids and all(s.isdecimal() for s in ids)
        counts[day]=len(ids)
        overlap.update(set(ids)&missing)
    pages=items=capped=similar=0
    direct=set()
    for sid in sorted(missing):
        first=read(file(sid+'-page1.json'))
        number=max(1,first['page_count'])
        assert 1<=number<=12
        capped+=int(first['result_count']==240)
        for j in range(1,number+1):
            page=first if j==1 else read(file(f'{sid}-page{j}.json'))
            assert page['page']==j and page['page_size']==20 and len(page['results'])<=20
            pages+=1
            for r in page['results']:
                assert r['provider']==r['source']=='jamendo'
                items+=1
                landing=r['foreign_landing_url'].replace('http://','https://')
                if valid(landing,sid):
                    direct.add(sid)
                if key(r['title'])==key(titles[sid]) and r.get('duration')==1000*duration[sid]:
                    similar+=1
    # An ID match must be verified against a separate detail record before use.
    assert not direct and not overlap
    return dict(previous=digest(D/'catalog_recheck.json'),manifest=digest(MANIFEST),missing=len(missing),
                maxcaps=dict(revision=REV,dated_files=counts,matched_ids=len(overlap)),
                openverse=dict(query='source=jamendo, quoted title only, filter_dead=false, page_size=20',
                               pages=pages,returned_entries=items,queries_at_240=capped,
                               normalized_title_and_duration=similar,matched_landing_ids=len(direct)),
                files=len(hashes),receipt_sha256=hashlib.sha256(json.dumps(hashes,sort_keys=True).encode()).hexdigest(),
                scope='Metadata replay only. No new verified attribution. No source selected, generated or scored.')


if __name__=='__main__':
    report=review()
    path=D/'catalog_revisit.json'
    check()
    if path.exists():
        assert read(path)==report
    else:
        with path.open('x') as stream:
            json.dump(report,stream,indent=2)
            stream.write(chr(10))
    print(report['missing'],report['openverse'],report['files'],report['receipt_sha256'])
