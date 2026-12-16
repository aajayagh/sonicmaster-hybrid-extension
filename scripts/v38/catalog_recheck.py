"""Replay a bounded catalog search from private metadata. No model, scores, or audio."""
import argparse
import collections
import csv
import hashlib
import json
import re
import sys
from pathlib import Path

from scripts.v37.remote import check
from .common import D, digest, read, save
from . import reference_credits as base

SOURCE = base.SOURCES
CACHE = base.CACHE
REV = '13090d785d071dcd617636deaa4a9775936ac995'
DATES = """2016-11-09 2016-11-14 2016-11-19 2018-07-02 2018-07-07
2019-04-13 2019-04-18 2019-04-23 2019-04-28 2021-12-18 2021-12-23
2021-12-28 2022-01-02 2022-03-23 2022-03-28 2022-04-02 2023-08-20 2023-08-25""".split()
TARGET = D/'catalog_recheck.json'


def canonical(obj):
    data = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(',', ':'))
    return hashlib.sha256(data.encode()).hexdigest()


def validate_sources():
    check()
    with (D/'source_checks.csv').open(newline='') as stream:
        records = list(csv.DictReader(stream))
    # A second capture of a changing site must retain its own dated, hashed receipt.
    assert len({row['id'] for row in records})==len(records)
    assert len({(row['url'],row['access_date_vn']) for row in records})==len(records)
    assert all(re.fullmatch(r'\d{4}-\d{2}-\d{2}',row['access_date_vn']) for row in records)
    for row in records:
        k = row['id']
        assert Path(k).name == k and k not in ('.','..')
        p = SOURCE/k
        assert p.stat().st_size == int(row['bytes']) and digest(p) == row['sha256'], k
        assert (SOURCE/(k+'.url')).read_text().strip() == row['url'], k
    return len(records)


def check_artist(artist_id, prior, receipts):
    """Retain both forms only when a current profile supports the historical artist ID."""
    sys.path.insert(0, str(SOURCE.parent/'tools'))
    from bs4 import BeautifulSoup
    f = CACHE/'artist'/(artist_id+'.html')
    view = BeautifulSoup(f.read_bytes(), 'html.parser')
    link = view.find('meta', property='og:url')['content']
    assert re.fullmatch(r'https://www\.jamendo\.com/artist/'+artist_id+r'/[^/]+', link)
    label = view.find('meta', property='og:title')['content']
    assert base.key(label.removesuffix(' | Jamendo Music | Free music downloads')) in prior
    receipts[str(f.relative_to(CACHE))] = digest(f)


def recheck(*, return_credits=False):
    check()
    names, initial = base.main(['--verify'])
    titles, train, val = base.roster()
    lengths = {}
    rows = collections.Counter()
    with base.MANIFEST.open(newline='') as stream:
        for item in csv.DictReader(stream):
            sid, duration = item['source_id'], float(item['duration'])
            assert duration > 0 and lengths.setdefault(sid, duration) == duration
            rows[sid] += 1
    assert set(rows) == train | val and set(rows.values()) == {7}
    receipt = {}
    def bind(path):
        receipt[str(path.relative_to(CACHE))] = digest(path)
        return read(path)
    for folder in ('track','whitespace'):
        for p in sorted((CACHE/folder).glob('*.json')):
            assert p.stem in titles and bind(p)['source_id'] == p.stem
    initial_gaps = {sid for sid in names if not names[sid]}
    assert len(initial_gaps) == initial['track_status']['404']
    assert all(read(CACHE/'track'/(sid+'.json'))['status'] == '404' for sid in initial_gaps)
    index = read(SOURCE/'maxcaps-source')
    assert index['sha'] == REV
    archive = {}
    records = {}
    for date in DATES:
        check()
        fn = date+'.jsonl'
        assert fn in {r['rfilename'] for r in index['siblings']}
        p = CACHE/'maxcaps'/fn
        archive[fn] = digest(p)
        for line, raw in enumerate(p.read_bytes().splitlines(), 1):
            if not raw.strip():
                continue
            rec = json.loads(raw)
            s = str(rec['id'])
            if s not in titles:
                continue
            assert base.valid(rec['shareurl'], s)
            assert base.key(rec['name']) == base.key(titles[s]) and float(rec['duration']) == lengths[s]
            artist, credit = str(rec['artist_id']), rec['artist_name']
            assert artist.isdecimal() and int(artist) > 0 and base.key(credit)
            entry = records.setdefault(s, dict(method='JamendoMaxCaps', artist=artist, name=credit, rows=[]))
            assert (entry['artist'],entry['name']) == (artist,credit)
            entry['rows'].append((fn,line))
    for sid, value in records.items():
        old = {base.key(i['name']) for i in names[sid]}
        if old and base.key(value['name']) not in old:
            check_artist(value['artist'], old, receipt)
        names[sid].append(value)

    remaining = {sid for sid in initial_gaps if not names[sid]}
    found, queries = set(), 0
    for sid in sorted(remaining):
        root = CACHE/'openverse'
        page1 = bind(root/(sid+'.json'))
        n = max(1, page1['page_count'])
        assert 1 <= n <= 12
        for p in range(1, n+1):
            page = page1 if p == 1 else bind(root/f'{sid}-{p}.json')
            queries += 1
            for row in page['results']:
                link = row['foreign_landing_url'].replace('http://','https://')
                if not base.valid(link, sid):
                    continue
                uid = row['id']
                assert re.fullmatch('[a-f0-9-]{36}', uid)
                item = bind(root/('item-'+uid+'.json'))
                assert all(item[k] == row[k] for k in ('id','source','foreign_landing_url','creator',
                                                       'creator_url','title','duration'))
                assert item['detail_url'] == 'https://api.openverse.org/v1/audio/'+uid+'/'
                assert item['source'] == item['provider'] == 'jamendo'
                assert base.key(item['title']) == base.key(titles[sid]) and base.key(item['creator'])
                assert float(item['duration']) == lengths[sid]*1000
                aid = re.fullmatch(r'https://www\.jamendo\.com/artist/([1-9]\d*)/[^/]+',item['creator_url'])
                assert aid and sid not in found
                names[sid].append(dict(method='Openverse/Jamendo', name=item['creator'],
                                       artist=aid.group(1), link=item['detail_url']))
                found.add(sid)
    assert all(len({int(v['artist']) for v in data if v['artist']}) <= 1 for data in names.values())
    def stats(group):
        n = sum(bool(names[s]) for s in group)
        return dict(roster=len(group), identified=n, unresolved=len(group)-n)
    report=dict(initial=digest(D/'credit_audit.json'), split=initial['split'], manifest=initial['manifest'],
                train=stats(train), validation=stats(val), catalog_flags=base.catalog_summary(names, train, val),
                multiple_names=sum(len({base.key(n['name']) for n in row})>1 for row in names.values()),
                maxcaps=dict(revision=REV, files=archive, records=sum(len(v['rows']) for v in records.values()),
                             distinct=len(records), recovered=len(initial_gaps-remaining)),
                openverse=dict(queries=len(remaining), pages=queries, recovered=len(found)),
                receipt_count=len(receipt), private_receipts=canonical(receipt), lookup=canonical(names),
                scope='Bounded metadata cross-check. No audio, scores, removal, artist attribution of performance or confirmation selection.')
    if return_credits:
        assert report==read(TARGET) and canonical(names)==report['lookup']
        return names
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    action = parser.add_mutually_exclusive_group()
    action.add_argument('--verify', action='store_true')
    action.add_argument('--create', action='store_true')
    opts = parser.parse_args()
    count = validate_sources()
    report = recheck()
    if opts.create:
        save(TARGET, report)
    if opts.verify or opts.create:
        assert read(TARGET) == report
    print('Checked', count, 'source records and metadata receipts')
    print({k:report[k] for k in ('train', 'validation', 'multiple_names', 'catalog_flags', 'openverse')})
    print('MaxCaps', {k:v for k,v in report['maxcaps'].items() if k not in ('revision','files')})
