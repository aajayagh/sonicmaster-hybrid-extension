"""Cross-check independent name fields before any R3 sampling. No waveform or scores."""
import argparse
from collections import Counter
import csv
import hashlib
import re
from urllib.parse import quote

from . import catalog_recheck as catalog, smd_repertoire as rep
from .audit import require
from .common import D, check, digest, read, save

ITEM='musopen-chopin-complete-works-flac'
INDEX='chopin36-files.json'
BOOK='chopin36-booklet.pdf'
REPORT=D/'chopin_catalog.json'
OP=re.compile(r'\bop(?:us)?\.?\s*(?:posth\.?\s*)?(\d+)\b')
NUM=re.compile(r'^[\s,.\-]*(?:nos?|nr)\.?\s*(\d+)(?:\s+and\s+(\d+))?\b')
LABEL='https://creativecommons.org/publicdomain/zero/1.0/'


def marker(s):
    s=rep.normalize(s)
    found=list(OP.finditer(s))
    if not found:
        return None
    require(len(found)==1,'ambiguous opus field')
    m=found[0]
    n=NUM.match(s[m.end():])
    return int(m[1]),frozenset(int(k) for k in n.groups() if k) if n else frozenset()


def relation(a,b):
    if a is None or b is None:
        return 'missing_both' if a is b else ('filename_only' if b is None else 'title_only')
    if a[0]!=b[0]:
        return 'different_opus'
    if bool(a[1])!=bool(b[1]):
        return 'one_number_missing'
    if not a[1]:
        return 'same_opus_only'
    return 'same_number' if a[1]==b[1] else 'different_number'


def compare(rows,history):
    """Report broad and narrower flags. A collection title does not imply a performance match."""
    old={i:marker(r['canonical_title']) for i,r in enumerate(history)
         if 'chopin' in rep.composers(r['canonical_composer'])}
    out=dict(history_rows=len(history),chopin_credits=len(old),
             chopin_with_opus=sum(v is not None for v in old.values()))
    for mode in ('shared_opus','explicit_number'):
        pairs={}
        for col in ('name','title'):
            links=set()
            for j,row in enumerate(rows):
                a=marker(row[col])
                if a is None:
                    continue
                for i,b in old.items():
                    if b and b[0]==a[0] and (mode=='shared_opus' or a[1]&b[1]):
                        links.add((j,i))
            pairs[col]=links
        a,b=pairs['name'],pairs['title']
        out[mode]=dict(filename_pairs=len(a),title_pairs=len(b),common=len(a&b),
                       union=len(a|b),files=len({j for j,i in a|b}),history=len({i for j,i in a|b}))
    return out


def summarize(rows):
    require(len({x['name'] for x in rows})==len(rows) and all(
        x['source']=='original' and x['artist']==x['creator'] and x['artist'].strip() and x['title'].strip()
        and x['format'] in ('Flac','24bit Flac') and re.fullmatch('[a-f0-9]{40}',x['sha1'])
        and re.fullmatch('[a-f0-9]{32}',x['md5']) and int(x['size'])>0 and 0<float(x['length'])<86400
        for x in rows),'catalog fields')
    groups=Counter(relation(marker(x['name']),marker(x['title'])) for x in rows)
    labels=Counter(r['artist'] for r in rows)
    variants=(('Olga Gurevich','OIga Gurevich'),('Christoph Zbinden','Cristoph Zbinden'))
    return dict(files=len(rows),at_least_30_seconds=sum(float(x['length'])>=30 for x in rows),
                formats=dict(sorted(Counter(x['format'] for x in rows).items())),
                distinct_file_triples=len({(x['sha1'],x['md5'],int(x['size'])) for x in rows}),
                file_rights_fields=sum(bool(x.get('rights') or x.get('licenseurl')) for x in rows),
                distinct_artist_strings=len(labels),possible_spellings=[[labels[x],labels[y]] for x,y in variants],
                opus_fields=dict(sorted(groups.items())))


def inspect():
    check()
    with (D/'source_checks.csv').open() as f:
        entries={r['id']:r for r in csv.DictReader(f)}
    held={}
    for k in (INDEX,BOOK,'cczero-license','r3-cc0-deed-17.html'):
        p=catalog.SOURCE/k
        require(not p.is_symlink() and p.stat().st_size==int(entries[k]['bytes'])
                and digest(p)==entries[k]['sha256'],'reference integrity')
        held[k]=entries[k]['sha256']
    require(entries[INDEX]['url']=='https://archive.org/metadata/'+ITEM,'collection URL')
    doc=read(catalog.SOURCE/INDEX)
    meta=doc['metadata']
    require(meta['identifier']==ITEM and meta['licenseurl']==LABEL and meta['publisher']=='Musopen',
            'collection metadata')
    note,=[x for x in doc['files'] if x['name'].endswith('.pdf')]
    b=(catalog.SOURCE/BOOK).read_bytes()
    require(entries[BOOK]['url']=='https://archive.org/download/'+ITEM+'/'+quote(note['name'])
            and b.startswith(b'%PDF') and len(b)==int(note['size']) and hashlib.md5(b).hexdigest()==note['md5']
            and hashlib.sha1(b).hexdigest()==note['sha1'],'booklet provenance')
    rows=[x for x in doc['files'] if x['name'].casefold().endswith('.flac')]
    require(len(rows)==214,'catalog size')
    history=read(rep.PRIOR)['rows']
    manifest=rep.bound(rep.PRIOR,rep.ORIGINAL)
    require(digest(rep.SOURCE)==read(rep.PROTOCOL)['metadata_sha256'],'history metadata')
    with rep.SOURCE.open(newline='') as f:
        rep.verify_history(history,list(csv.DictReader(f)))
    markers={k:compare(rows,[r for r in history if r['role']==k]) for k in ('confirm','C5')}
    markers['union']=compare(rows,history)
    for mode in ('shared_opus','explicit_number'):
        for field in ('filename_pairs','title_pairs','common','union','history'):
            require(markers['union'][mode][field]==sum(markers[k][mode][field] for k in ('confirm','C5')),
                    'nonadditive flags')
    credits=catalog.recheck(return_credits=True)
    titles,training,validation=catalog.base.roster()
    require(set(credits)==set(titles)==training|validation and len(titles)==500,'development records')
    key=catalog.base.key
    artists={key(r['artist']) for r in rows}
    labels={key(r[k].removesuffix('.flac')) for r in rows for k in ('name','title')}
    match={}
    for group,ids in [('train',training),('validation',validation)]:
        match[group]=dict(records=len(ids),with_credit=sum(bool(credits[i]) for i in ids),
            exact_credit=sum(any(key(x['name']) in artists for x in credits[i]) for i in ids),
            exact_title=sum(key(titles[i]) in labels for i in ids))
    return dict(scope='Metadata only. Opus numbers are flags for investigation, never audio identities.',
                inputs=held,collection_label=LABEL,booklet_checked=True,prior_manifest=manifest,
                catalog=summarize(rows),history_flags=markers,development_text=match,
                audio_accessed=False,performance_scores_used=False,rights_cleared=False,cohort_selected=False)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    result=inspect()
    if args.check:
        require(read(REPORT)==result,'metadata drift')
    else:
        save(REPORT,result)
    print(digest(REPORT),result['catalog'],result['history_flags']['union'],result['development_text'])
