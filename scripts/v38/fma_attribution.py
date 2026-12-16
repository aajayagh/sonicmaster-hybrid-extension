"""Catalog-only sensitivity to a third exact license URL and to the artist-name search domain."""
from collections import Counter,defaultdict
import argparse
import ast
import csv
import io
import zipfile

from . import fma_full_flags as prior
from .common import D,LOCAL,check,digest,read,save
from .fma_directory import ARCHIVE,URLS,require

OUT=D/'fma_attribution.json'
EXTRA='https://creativecommons.org/licenses/by/3.0/'
LABELS=(*URLS,EXTRA)


def compare(records,old_names,old_titles,long,short,all_artist_names):
    """Aggregate metadata only. No named outputs, ranking, draw, or sample eligibility."""
    full_groups=prior.full.group_index(long)
    cut_groups=prior.full.group_index(short)
    def matches(i):
        return ((full_groups[long[i]] | cut_groups[short[i]] |
                 full_groups.get(short[i],set()) | cut_groups.get(long[i],set()))-{i})
    flags={i for i,(artist,name,title,_,_) in records.items()
           if name in old_names or title in old_titles or matches(i)}
    def table(urls,universe):
        aliases=defaultdict(set)
        for i,(a,credit) in universe.items():
            if credit:
                aliases[credit].add(a)
        def counts(group):
            return dict(tracks=len(group),artist_ids=len({row[0] for row in group}),
                        name_keys=len({row[1] for row in group if row[1]}))
        rows=[(i,v) for i,v in records.items() if v[3] in urls]
        both=[(i,v) for i,v in rows if v[4][:2]==(True,True)]
        no_text=[(i,v) for i,v in both if v[4][2:]==(False,False)]
        unmarked=[(i,v) for i,v in no_text if i not in flags]
        consistent=[v for _,v in unmarked if v[1] and aliases.get(v[1])=={v[0]}]
        return dict(total=counts([v for _,v in rows]),both=counts([v for _,v in both]),
                    no_text=counts([v for _,v in no_text]),unmarked=counts([v for _,v in unmarked]),
                    unambiguous=counts(consistent),
                    flagged=sum(i in flags for i,_ in rows),
                    repeated_digest=sum(bool(matches(i)) for i,_ in rows),
                    conflicting_license=sum(any(x in records and records[x][3]!=r[3]
                                            for x in matches(i)) for i,r in rows))
    scoped={i:v[:2] for i,v in records.items() if v[3] in URLS}
    return dict(original_label_universe=table(URLS,scoped),original_all_names=table(URLS,all_artist_names),
                by3_all_names=table([EXTRA],all_artist_names),union_all_names=table(LABELS,all_artist_names))


def inspect():
    check()
    archive_hash=digest(ARCHIVE)
    base=read(prior.OUT)
    require(archive_hash==base['metadata'])
    old,names,titles,_,fields=prior.joint.metadata_fields()
    full=prior.full
    require(digest(full.OUT)==base['full_list'] and digest(full.short.OUT)==base['short_list'])
    _,meta,end=full.checksum_metadata()
    long=full.short.parse(full.short.decode((prior.CACHE/'full.checksums-header-data').read_bytes(),meta,end))
    short,_=full.short.load('large',2,False)
    require(set(short)==set(long) and len(long)==106574)
    normalize=prior.joint.credits.old.base.key
    raw={}
    names_all={}
    labels,labels_published=Counter(),Counter()
    differences=Counter()
    extras={}
    csv.field_size_limit(3_000_000)
    with zipfile.ZipFile(ARCHIVE) as z:
        def opened(name):
            require(name in ['tracks','raw_tracks'])
            return io.TextIOWrapper(z.open('fma_metadata/'+name+'.csv'),encoding='utf-8')
        with opened('raw_tracks') as f:
            for row in csv.DictReader(f):
                label=row['license_url'].strip().replace('http://','https://')
                if label!=EXTRA or not row['artist_id'] or not row['track_id']:
                    continue
                i=int(row['track_id'])
                require(i not in raw)
                key=row['license_title'].strip()
                labels[key]+=1
                raw[i]=(int(row['artist_id']),normalize(row['artist_name']),normalize(row['track_title']),
                        prior.joint.voice.indicator(row['track_instrumental'].strip()),
                        bool(row['track_language_code'].strip()),bool(row['track_lyricist'].strip()),key)
        with opened('tracks') as f:
            rows=csv.reader(f)
            header=list(zip(next(rows),next(rows),strict=True))
            require(next(rows)[0]=='track_id')
            by=header.index(('artist','id'))
            name=header.index(('artist','name'))
            genres=header.index(('track','genres_all'))
            title=header.index(('track','license'))
            for row in rows:
                i=int(row[0])
                require(i not in names_all)
                current=(int(row[by]),normalize(row[name]))
                names_all[i]=current
                if i not in raw:continue
                a,credit,track,flag,lang,lyric,license_name=raw[i]
                require(current[0]==a and i not in old and i not in extras)
                if current[1]!=credit:differences['artist_name']+=1
                if row[title].strip()!=license_name:differences['license_title']+=1
                labels_published[license_name]+=1
                values=ast.literal_eval(row[genres])
                require(isinstance(values,list) and all(type(v) is int for v in values))
                extras[i]=(a,credit,track,EXTRA,(flag,fields['genre_code'] in values,lang,lyric))
    require(set(names_all)==set(long) and set(extras)==set(raw)&set(long))
    original=read(prior.joint.RECORD)['counts'][EXTRA]
    require(len(raw)==original['distinct_track_ids'] and set(labels)==set(original['labels']))
    require(len({v[0] for v in raw.values()})==original['distinct_artist_ids'])
    tables=compare({**old,**extras},names,titles,long,short,names_all)
    reference=tables['original_label_universe']
    require(reference['flagged']==base['combined_flags'] and
            reference['total']['tracks']==base['scope_ids'] and
            all(val==base['metadata_case_after'][key] for key,val in reference['unambiguous'].items()))
    require(tables['union_all_names']['total']['tracks']==len(old)+len(extras))
    source=LOCAL.parent/'sources'/'ccby-v3'
    with (D/'source_checks.csv').open() as f:
        record,=[v for v in csv.DictReader(f) if v['id']=='ccby-v3']
    require(record['sha256']==digest(source) and record['url']==EXTRA+'legalcode.en')
    return dict(metadata_sha=archive_hash,baseline_sha=digest(prior.OUT),legal_text_sha=record['sha256'],
                extra_url=EXTRA,raw_label_titles=dict(labels),released_label_titles=dict(labels_published),
                raw_published_mismatch=dict(differences),released_catalog=len(names_all),tables=tables,
                rule='Exact normalized public artist-name key must map to just the same ID in the indicated universe. License conflicts are counted only among the three URL groups. A missing name does not qualify.',
                selected=False,audio_read=False,eligibility_granted=False)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--new',action='store_true')
    args=ap.parse_args()
    record=inspect()
    if args.new:
        save(OUT,record)
    require(read(OUT)==record)
    print('Verified catalog',digest(OUT))
    print(record['raw_label_titles'],record['released_label_titles'],record['raw_published_mismatch'])
    for group,tab in record['tables'].items():
        print(group,tab)
