"""Check the units and rights labels in published catalogs. No signal, media URL or cohort."""
import argparse
import csv
import re
from collections import Counter
from itertools import combinations, product
from urllib.parse import urlparse

from . import catalog_recheck as old, smd_repertoire as rep
from .audit import require
from .common import D, check, digest, read, save

REPORT = D/'bach_catalog.json'
ITEMS = {
    'r3-ogv-catalog-17.json': 'OpenGoldbergVariations',
    'r3-ogv-cc-17.json': 'cassetteur-open-goldberg-v1',
    'r3-ogv-peer-17.json': 'The_Open_Goldberg_Variations-11823',
    'r3-ogv-jam-17.json': 'jamendo-113109',
    'r3-wtc-catalog-17.json': 'bach-well-tempered-clavier-book-1',
    'r3-wtc-master-17.json': 'master-tracks-the-open-well-tempered-clavier',
    'r3-fugue-cc-17.json': 'cassetteur-art-of-the-fugue-v1',
    'r3-fugue-peer-17.json': 'pandacd-715-js-bach-the-art-of-the-fugue-kunst-der-fuge-bwv-1080'
}
ARTIST = 'Kimiko Ishizaka'
FORMATS = {'VBR MP3','24bit Flac'}


def original_audio(doc, item):
    meta = doc['metadata']
    require(meta['identifier']==item and meta['creator']==ARTIST,'edition')
    license_url = urlparse(meta['licenseurl'])
    require(license_url.scheme in ('https','http') and license_url.netloc=='creativecommons.org',
            'license host')
    rows = [f for f in doc['files'] if f['source']=='original' and f['format'] in FORMATS]
    rows.sort(key=lambda f:int(f['track']))
    require(rows and [int(f['track']) for f in rows]==list(range(1,len(rows)+1)), 'track numbers')
    require(len({f['format'] for f in rows})==1 and all(f['artist']==ARTIST and f['title'].strip() and
            0<float(f['length'])<86400 and re.fullmatch('[a-f0-9]{40}',f['sha1']) and
            re.fullmatch('[a-f0-9]{32}',f['md5']) for f in rows),'track fields')
    return rows,dict(format=rows[0]['format'],files=len(rows),label=license_url.path,
                     edition_year=meta['date'][:4],distinct_checksums=len(checksums(rows)))


def checksums(rows):
    return {(f['sha1'],f['md5'],int(f['size'])) for f in rows}


def boundaries(rows):
    require('Aria' in rows[0]['title'] and 'Aria da Capo' in rows[-1]['title'],'outer tracks')
    groups = [tuple(map(int,re.findall(r'Variatio (\d+)',r['title']))) for r in rows[1:-1]]
    require(all(groups) and [n for g in groups for n in g]==list(range(1,31)),'variation sequence')
    return [list(g) for g in groups if len(g)>1]


def parts(rows):
    found = []
    for r in rows:
        match = re.match(r'^([1-4])/4 - Mic (\d{2})\b',r['title'])
        require(match,'unrecognized microphone')
        found.append(tuple(map(int,match.groups())))
    require(Counter(found)==Counter(product(range(1,5),range(1,12))),'microphone grid')
    return dict(parts=4,microphones=11,files=len(rows))


def overlap(titles,history):
    counts = Counter(int(x) for title in titles for x in re.findall(r'\bBWV (\d+)',title))
    require(counts==Counter({k:2 for k in range(846,870)}),'two WTC I titles per marker')
    matches = [(i,n) for i,row in enumerate(history) for code,n in rep.terms(row['canonical_title'])
               if code=='bwv' and n in counts]
    return dict(titles=len(titles),history=len(history),markers=len({n for _,n in matches}),
                history_rows=len({i for i,_ in matches}),titles_flagged=sum(counts[n] for n in {n for _,n in matches}),
                pairs=sum(counts[n] for _,n in matches))


def inspect():
    check()
    with (D/'source_checks.csv').open() as f:
        registered = {row['id']:row for row in csv.DictReader(f)}
    rows,editions,inputs = {},{},{}
    for key,item in ITEMS.items():
        path = old.SOURCE/key
        source = registered[key]
        require(source['url']=='https://archive.org/metadata/'+item and not path.is_symlink() and
                digest(path)==source['sha256'] and path.stat().st_size==int(source['bytes']),'source identity')
        inputs[key] = source['sha256']
        name = key[3:-8]
        rows[name],editions[name] = original_audio(read(path),item)
    require(len(rows)==8,'scope')
    common = {a+' / '+b:len(checksums(rows[a])&checksums(rows[b])) for a,b in combinations(sorted(rows),2)}
    gold = {k:boundaries(v) for k,v in rows.items() if k.startswith('ogv-')}
    require(len(gold)==4,'Goldberg edition count')
    master = parts(rows['wtc-master'])
    tracks = [re.match(r'^\d{2}-(\d+)-',f['name']) for f in rows['ogv-jam']]
    require(all(tracks),'catalog identifiers')
    ids = {match.group(1) for match in tracks}
    require(len(ids)==len(tracks),'duplicate Jamendo identifier')
    credits = old.recheck(return_credits=True)
    titles,training,validation = old.base.roster()
    require(set(credits)==set(titles)==training|validation and len(titles)==500,'historical coverage')
    seen = {k for k,v in credits.items() if any('ishizaka' in old.base.key(r['name']) for r in v)}
    matched = dict(ids=len(ids),training=len(ids&training),validation=len(ids&validation),
                   old_credits_containing_surname=len(seen),history=len(credits))
    manifest = rep.bound(rep.PRIOR,rep.ORIGINAL)
    require(digest(rep.SOURCE)==read(rep.PROTOCOL)['metadata_sha256'],'MAESTRO source')
    history = read(rep.PRIOR)['rows']
    with rep.SOURCE.open(newline='') as f:
        rep.verify_history(history,list(csv.DictReader(f)))
    work = [f['title'] for f in rows['wtc-catalog']]
    markers = {key:overlap(work,[row for row in history if row['role']==key]) for key in ('confirm','C5')}
    markers['union'] = overlap(work,history)
    require(markers['union']['pairs']==sum(markers[k]['pairs'] for k in ('confirm','C5')),'pair totals')
    return dict(scope='catalog_only',rights_verified=False,cohort_selected=False,audio_accessed=False,
                inputs=inputs,prior_manifest=manifest,editions=editions,matching_file_records=common,
                grouped_variations=gold,microphone_grid=master,jamendo=matched,work_markers=markers)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    args = parser.parse_args()
    result = inspect()
    if not args.check and not REPORT.exists():
        save(REPORT,result)
    require(read(REPORT)==result,'catalog evidence changed')
    print(digest(REPORT),result['jamendo'],result['work_markers'])
    print({k:v for k,v in result['matching_file_records'].items() if v},result['grouped_variations'])
