"""Read-only overlap counts. Neither form a roster nor access audio or quality metrics."""
import argparse
from collections import Counter, defaultdict
import csv
import io
import zipfile

from . import catalog_recheck as old
from . import fma_checksums as catalog
from .fma_directory import ARCHIVE, SOURCE, RECORD, URLS, require
from .common import D, digest, read, save
from scripts.v37.remote import check

OUT=D/'fma_credit_check.json'


def credits(rows, labels):
    matches={}
    for row in rows:
        if not row['track_id'] or int(row['track_id']) not in labels:
            continue
        idx=int(row['track_id'])
        aid,url=labels[idx]
        require(idx not in matches and int(row['artist_id'])==aid)
        require(row['license_url'].strip().replace('http://','https://')==url and url in URLS)
        matches[idx]=(old.base.key(row['artist_name']),old.base.key(row['track_title']))
    require(matches.keys()==labels.keys())
    return matches


def audit():
    check()
    lookup=old.recheck(return_credits=True)
    titles,train,val=old.base.roster()
    require(set(titles)==set(lookup)==train|val)
    internal={k:{old.base.key(row['name']) for row in items} for k,items in lookup.items()}
    names={s for group in internal.values() for s in group if s}
    songs={old.base.key(title) for title in titles.values()}-{''}
    pairs={(credit,old.base.key(titles[k])) for k,items in internal.items()
           for credit in items if credit and old.base.key(titles[k])}
    require(digest(ARCHIVE)==read(RECORD)['sha256'])
    scope,labels=catalog.catalog()
    checks=read(catalog.OUT)
    require(checks['directory_sha256']==digest(catalog.CENTRAL))
    require(read(catalog.CENTRAL)['catalog_and_headers']==digest(SOURCE))
    with zipfile.ZipFile(ARCHIVE) as z, z.open('fma_metadata/raw_tracks.csv') as f:
        tracks=credits(csv.DictReader(io.TextIOWrapper(f,encoding='utf-8')),labels)
    result={}
    for rank,name in enumerate(catalog.SIZES):
        entries,proof=catalog.load(name,rank,False)
        require(checks['subsets'][name]['proof']==proof)
        require(set(entries)=={k for k,v in scope.items() if catalog.SIZES.index(v)<=rank})
        group=labels.keys()&entries.keys()
        require(len(group)==checks['subsets'][name]['summary']['tagged_ids'])
        freq=Counter(entries.values())
        by_artist_id=defaultdict(set)
        by_artist_name=defaultdict(set)
        for k in group:
            aid=labels[k][0]
            credit,title=tracks[k]
            if credit:
                by_artist_id[aid].add(credit)
                by_artist_name[credit].add(aid)
        conflicts={k for k in group if tracks[k][0] in names}
        titles_only={k for k in group if tracks[k][1] in songs}
        not_unique={k for k in group if freq[entries[k]]>1}
        overlap={k for k in group if tracks[k] in pairs}
        require(overlap<=conflicts&titles_only)
        result[name]=dict(metadata_ids=len(group),without_artist_name=sum(not tracks[k][0] for k in group),
            without_track_name=sum(not tracks[k][1] for k in group),
            names_with_multiple_artist_ids=sum(len(v)>1 for v in by_artist_name.values()),
            artist_ids_with_multiple_names=sum(len(v)>1 for v in by_artist_id.values()),
            shared_credit_strings=len(names&by_artist_name.keys()),same_artist_name_ids=len(conflicts),
            same_title_ids=len(titles_only),same_artist_and_title_ids=len(overlap),
            same_title_and_any_credit_ids=len(conflicts&titles_only),
            other_id_same_archive_digest=len(not_unique),
            any_flagged_ids=len(conflicts|titles_only|not_unique))
    return dict(fma_metadata=digest(RECORD),checksums=digest(catalog.OUT),
        credits=digest(old.TARGET),internal_sources=len(internal),
        internal_with_artists=sum(bool(v) for v in internal.values()),subsets=result,
        scope='Catalog labels only against 500 internal development sources. HTML unescape, NFC, casefold, '
              'whitespace normalization. Flags indicate equal strings or publisher hashes within the same FMA '
              'archive. No inference of independence, recording identity or licensing. No sources selected.')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--create',action='store_true')
    args=parser.parse_args()
    result=audit()
    if args.create:
        save(OUT,result)
    require(result==read(OUT))
    for key,value in result['subsets'].items():
        print(key,value)
    print('Verified',digest(OUT))
