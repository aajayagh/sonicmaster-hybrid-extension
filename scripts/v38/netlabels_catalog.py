"""Reconcile two archived searches with file ancestry for repeated titles. No audio I/O."""
import argparse
from collections import Counter, defaultdict
import csv
import html
import re
from urllib.parse import parse_qs, urlsplit

from . import catalog_recheck as prior
from .album_catalog import normalized
from .audit import require
from .common import D, check, digest, read, save
from .deam_history import against_sources

REPORT = D/'netlabels_catalog.json'
QUERY = 'collection:netlabels AND mediatype:audio AND licenseurl:http*publicdomain*zero*'
COLUMNS = 'identifier,title,creator,licenseurl,date,format,collection,mediatype'
FLAC = {'Flac', '24bit Flac'}
FORMATS = FLAC | {'WAVE', 'VBR MP3', 'Ogg Vorbis'}
PAIRS = {
    'twin': ('AMAIAURRALive10112014ZarataMadrid', 'AMAIAURRALive10112014ZarataMadrid_201503'),
    'other': ('deephardnfakecore', 'deephardnfakecore_20131023'),
}


def index(doc, url, query, limit):
    u = urlsplit(url)
    args = parse_qs(u.query, strict_parsing=True)
    require(u.scheme == 'https' and u.netloc == 'archive.org' and u.path == '/advancedsearch.php'
            and not u.fragment and args == {'q':[query], 'fl[]':COLUMNS.split(','),
            'sort[]':['identifier asc'], 'rows':[str(limit)], 'page':['1'], 'output':['json']}, 'query URL')
    header = doc['responseHeader']
    row = header['params']
    require(header['status'] == 0 and row['fields'] == COLUMNS and row['sort'] == 'identifier asc'
            and row['wt'] == 'json' and row['rows'] == limit and row['start'] == 0
            and html.unescape(row['qin']) == html.unescape(row['query']) == query, 'response query')
    page = doc['response']
    docs = page['docs']
    keys = [x['identifier'] for x in docs]
    require(page['start'] == 0 and len(keys) == page['numFound'] <= limit
            and keys == sorted(keys, key=str.casefold) and len(keys) == len(set(keys)), 'partial or repeated item')
    for x in docs:
        require(x['mediatype'] == 'audio' and 'netlabels' in x['collection']
                and all(isinstance(x[k], list) and x[k] and len(set(x[k])) == len(x[k])
                        for k in ('collection', 'format'))
                and isinstance(x['title'], str) and isinstance(x.get('creator',''), str)
                and re.fullmatch(r'https?://creativecommons\.org/publicdomain/zero/1\.0/',x['licenseurl']),
                'ambiguous item label')
    return dict(zip(keys, docs, strict=True))


def duplicates(rows):
    names = defaultdict(list)
    for key, row in rows.items():
        name = normalized(row['title'])
        if name:
            names[name].append(key)
    return {tuple(sorted(ids)) for ids in names.values() if len(ids) > 1}


def files(row, doc):
    meta = doc['metadata']
    items = {x['name']:x for x in doc['files']}
    require(all(row.get(k) == meta.get(k) for k in ('identifier','creator','mediatype','title','licenseurl'))
            and len(items) == len(doc['files']) == doc['files_count']
            and {x['format'] for x in items.values()} == set(row['format']), 'file manifest mismatch')
    evidence = defaultdict(list)
    for x in items.values():
        if x['format'] not in FORMATS:
            require('length' not in x, 'unclassified duration')
            continue
        kind = x['source']
        if kind == 'derivative':
            root = items.get(x.get('original'), {})
            require(root.get('source') == 'original' and root['format'] in FORMATS, 'missing original')
        else:
            require(kind == 'original' and 'original' not in x, 'unknown parent')
        require(re.fullmatch('[0-9a-f]{40}', x['sha1']) and re.fullmatch('[0-9a-f]{32}', x['md5'])
                and re.fullmatch('[0-9a-f]{8}', x['crc32']) and int(x['size']) > 0, 'invalid digest')
        evidence[kind, x['format']].append((int(x['size']), x['sha1'], x['md5'], x['crc32']))
    return evidence


def compare(a, b):
    """Compare multisets. Two missing files do not count as a match."""
    result = {}
    for key in sorted(set(a) | set(b)):
        left, right = a.get(key, []), b.get(key, [])
        shared = Counter(left) & Counter(right)
        sizes = Counter(x[0] for x in left) & Counter(x[0] for x in right)
        result['/'.join(key)] = dict(first=len(left), second=len(right), same_size=sum(sizes.values()),
                                     shared_signatures=sum(shared.values()))
    return result


def count(rows, titles, credits, train, val):
    keys = {k:((normalized(x.get('creator','')),normalized(x['title'])),None) for k,x in rows.items()}
    usable = {k:v for k,v in keys.items() if v[0][1]}
    return dict(items=len(keys), missing_date=sum('date' not in x for x in rows.values()),
                missing_creator=sum(not c for (c,t),_ in keys.values()),
                distinct_creator_keys=len({c for (c,t),_ in keys.values() if c}),
                empty_title_key=len(keys)-len(usable), repeated_title_sets=len(duplicates(rows)),
                metadata_and_torrent_only=sum(set(x['format']) <= {'Metadata','Archive BitTorrent'}
                                              for x in rows.values()),
                scheme=dict(Counter(urlsplit(x['licenseurl']).scheme for x in rows.values())),
                advertised_formats={k:sum(k in x['format'] for x in rows.values())
                                    for k in ('Flac','24bit Flac','WAVE')},
                title_check={name:against_sources(usable, subset, titles, credits)
                             for name,subset in [('train',train),('validation',val)]})


def inspect():
    check()
    prior.validate_sources()
    with (D/'source_checks.csv').open(newline='') as stream:
        records = {x['id']:x for x in csv.DictReader(stream)}
    pins = {}
    def capture(stem, url=None):
        name = 'nl23-'+stem+'.json'
        source = records[name]
        require(url is None or source['url'] == url, 'wrong item address')
        pins[name] = source['sha256']
        return read(prior.SOURCE/name)
    base = 'https://archive.org/metadata/'
    require(capture('meta',base+'netlabels/metadata')['result']['identifier'] == 'netlabels', 'collection')
    all_items = index(capture('all'),records['nl23-all.json']['url'],QUERY,3500)
    filtered = index(capture('flac'),records['nl23-flac.json']['url'],QUERY+' AND format:"Flac"',750)
    require(filtered == {k:x for k,x in all_items.items() if FLAC.intersection(x['format'])},
            'format result differs from local filter')
    combined = {k:x for k,x in all_items.items() if (FLAC | {'WAVE'}).intersection(x['format'])}
    require(duplicates(all_items) == set(PAIRS.values()), 'unreviewed title collision')
    matches = {}
    for tag, pair in PAIRS.items():
        left,right = [files(all_items[key],capture(tag+'-'+suffix,base+key))
                      for key,suffix in zip(pair,'ab',strict=True)]
        matches[tag] = dict(ids=list(pair),counts=compare(left,right),
                            same_title=all_items[pair[0]]['title']==all_items[pair[1]]['title'],
                            same_creator=all_items[pair[0]].get('creator')==all_items[pair[1]].get('creator'))
    credits = prior.recheck(return_credits=True)
    titles,train,val = prior.base.roster()
    require(train.isdisjoint(val) and train | val == set(credits) == set(titles), 'credits')
    groups = {k:count(rows,titles,credits,train,val)
              for k,rows in [('all',all_items),('flac',filtered),('wave_or_flac',combined)]}
    return dict(source_sha256=pins, history_sha256=digest(prior.TARGET), groups=groups, pairs=matches,
                audio_opened=False, rights_cleared=False, stereo_verified=False, cohort_selected=False,
                scope='Item-level index labels. Original and derivative file descriptions checked only '
                      'for both repeated nonempty title keys. No verification of file bytes or rights.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    args = parser.parse_args()
    data = inspect()
    if not args.check:
        save(REPORT,data)
    require(data == read(REPORT),'Netlabels snapshot changed')
    print(digest(REPORT),{k:v['items'] for k,v in data['groups'].items()})
