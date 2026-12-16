"""Replay catalog and saved HTML only. Do not fetch media, choose a cohort or infer rights."""
import argparse
from collections import Counter
import csv
import io
import json
import sys
from urllib.parse import urlsplit
from zipfile import ZipFile

from . import catalog_recheck as old, fma_checksums as sums
from .audit import require
from .common import D, check, digest, read, save
from .fma_catalog import ARCHIVE, RECORD
from .smd_repertoire import bound

REV = 'e34d1883a83ad40012ac3de28603728587d615be'
OUT = D/'fma_cc0_pages.json'
LABEL = 'https://creativecommons.org/publicdomain/zero/1.0/'
PAGES = (20086, 115684, 155277)


def link(url):
    parts = urlsplit(url)
    require(parts.scheme in ('http', 'https') and parts.netloc == 'freemusicarchive.org'
            and parts.path.startswith('/music/') and not parts.fragment and not parts.query,
            'not a catalog path')
    return 'https://' + parts.netloc + parts.path.rstrip('/')


def spots(rows):
    ids = sorted(idx for idx,row in rows.items() if row['track_url'].strip())
    require(len(ids)>=3 and len({link(rows[k]['track_url']) for k in ids})==len(ids),
            'missing or duplicated catalog URLs')
    return [ids[0], ids[len(ids)//2], ids[-1]]


def page(data, row):
    sys.path.insert(0, str(old.SOURCE.parent/'tools'))
    from bs4 import BeautifulSoup
    view = BeautifulSoup(data, 'html.parser')
    titles = view.select('[property="dc:title"]')
    credits = view.select('[property="cc:attributionName"]')
    labels = view.select('[rel~="license"]')
    require(len(titles)==len(credits)==1 and len(labels)==2 and
            all(a.name=='a' and a.get('href')==LABEL for a in labels), 'license or markup drift')
    text = lambda el: ' '.join(el.stripped_strings)
    require(text(titles[0])==row['track_title'] and text(credits[0])==row['artist_name']
            and bool(text(titles[0])) and bool(text(credits[0])), 'title or credit drift')
    fields = [json.loads(el['data-track-info']) for el in view.select('[data-track-info]')]
    require(len(fields)==2 and fields[0]==fields[1], 'inconsistent track descriptors')
    item = fields[0]
    artist = link(row['artist_url'])
    track = link(row['track_url'])
    require(item['id']==int(row['track_id']) and item['title']==row['track_title'] and
            item['artistName']==row['artist_name'] and link(item['url'])==track and
            link(item['artistUrl'])==artist, 'track identity drift')
    credit = link(credits[0]['href'])
    require(credit in (artist, artist+'/contact'), 'unexpected credit link')
    return dict(track_id=item['id'], matching_track_path=True, matching_track_title=True,
                matching_artist_name=True, matching_descriptor_artist_path=True,
                matching_album_title=item['albumTitle']==row['album_title'],
                descriptors=len(fields), cc0_links=len(labels),
                credit_path='artist' if credit==artist else 'artist/contact')


def inspect():
    check()
    proofs = {f.name:bound(f,REV) for f in (RECORD, sums.OUT, old.TARGET, D/'fma_credit_check.json')}
    meta = read(RECORD)
    require(digest(ARCHIVE)==meta['sha256'], 'archive changed')
    csv.field_size_limit(3000000)
    rows = {}
    with ZipFile(ARCHIVE) as z, z.open(meta['member']) as raw:
        for r in csv.DictReader(io.TextIOWrapper(raw, encoding='utf-8')):
            if r['license_url'].strip().replace('http://','https://')==LABEL:
                idx = int(r['track_id'])
                require(idx not in rows and r['artist_id'], 'track ID')
                rows[idx] = r
    counts = meta['counts'][LABEL]
    require(len(rows)==counts['distinct_track_ids'] and
            len({r['artist_id'] for r in rows.values()})==counts['distinct_artist_ids'], 'label counts')
    sample = spots(rows)
    require(tuple(sample)==PAGES, 'different page sample')
    with (D/'source_checks.csv').open(newline='') as f:
        registry = list(csv.DictReader(f))
    examples = []
    for idx in sample:
        name = f'fma-cc0-{idx}.html'
        rec, = [r for r in registry if r['id']==name]
        src = old.SOURCE/name
        require(src.stat().st_size==int(rec['bytes']) and digest(src)==rec['sha256'] and
                (old.SOURCE/(name+'.url')).read_text().strip()==rec['url'] and
                link(rec['url'])==link(rows[idx]['track_url']), 'page binding')
        examples.append(dict(page(src.read_text(encoding='utf-8'),rows[idx]), **rec))
    lookup = old.recheck(return_credits=True)
    titles,train,val = old.base.roster()
    require(set(titles)==set(lookup)==train|val,'credit coverage')
    key = old.base.key
    names = {key(a['name']) for entries in lookup.values() for a in entries}-{''}
    tracks = {key(t) for t in titles.values()}-{''}
    stats = {}
    for rank,name in enumerate(sums.SIZES):
        entries,proof = sums.load(name,rank,False)
        require(proof==read(sums.OUT)['subsets'][name]['proof'],'archive subset')
        freq = Counter(entries.values())
        group = rows.keys() & entries.keys()
        credit = {k for k in group if key(rows[k]['artist_name']) in names}
        title = {k for k in group if key(rows[k]['track_title']) in tracks}
        repeated = {k for k in group if freq[entries[k]]>1}
        stats[name] = dict(labelled=len(group), artist_ids=len({rows[k]['artist_id'] for k in group}),
                           missing_urls=sum(not rows[k]['track_url'].strip() for k in group),
                           repeated_publisher_sha1=len(repeated), shared_credit=len(credit),
                           shared_title=len(title), any_flag=len(repeated|credit|title),
                           inspected_ids=sorted(set(sample)&group))
    return dict(source_revision=REV, sources=proofs, scope='Catalog only. No inference of rights or independence.',
                label=LABEL, counts=counts, available_track_urls=sum(bool(r['track_url'].strip()) for r in rows.values()),
                positions='0, n//2, n-1 by numeric track ID among nonempty URLs', examples=examples,
                subsets=stats, historical_sources=len(lookup),
                sources_with_credits=sum(any(key(x['name']) for x in v) for v in lookup.values()),
                audio_accessed=False, cohort_selected=False, rights_cleared=False, performance_scored=False)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--create', action='store_true')
    args = parser.parse_args()
    result = inspect()
    if args.create:
        save(OUT,result)
    require(result==read(OUT),'receipt drift')
    print('Checked',len(result['examples']),'catalog pages only',digest(OUT))
