"""Count intersections of published metadata fields without naming or sampling any source."""
import argparse
import ast
from collections import Counter,defaultdict
import csv
import io
import zipfile

from scripts.v37.remote import check
from . import fma_credit_check as credits, fma_voice_fields as voice
from .common import D,digest,read,save
from .fma_directory import ARCHIVE,RECORD,URLS,require

OUT=D/'fma_joint_fields.json'


def summarize(records):
    """Records are artist ID, normalized artist, license label, four flags and review marker."""
    by_name=defaultdict(set)
    for artist,name,*_ in records:
        if name:
            by_name[name].add(artist)
    bins=defaultdict(list)
    for artist,name,url,fields,flagged in records:
        require(url in URLS and len(fields)==4 and all(type(f) is bool for f in fields))
        require(type(flagged) is bool)
        raw,genre,language,lyricist=fields
        both=raw and genre
        if both:
            bins['both'].append((artist,name,url))
        if both and not language and not lyricist:
            bins['both_without_text'].append((artist,name,url))
            if not flagged:
                bins['both_without_text_or_flags'].append((artist,name,url))
                if name and len(by_name[name])==1:
                    bins['both_unique_artist_key_without_text_or_flags'].append((artist,name,url))
        if not any(fields):
            bins['no_indicators'].append((artist,name,url))
    def counts(rows):
        return dict(tracks=len(rows),artist_ids=len({a for a,_,_ in rows}),
                    name_keys=len({n for _,n,_ in rows if n}))
    names=('both','both_without_text','both_without_text_or_flags',
           'both_unique_artist_key_without_text_or_flags','no_indicators')
    table={}
    for key in names:
        group=bins[key]
        tab=dict(**counts(group),by_license={url:counts([v for v in group if v[2]==url]) for url in URLS})
        require(sum(d['tracks'] for d in tab['by_license'].values())==tab['tracks'])
        table[key]=tab
    return table


def metadata_fields():
    check()
    v=read(voice.OUT)
    c=read(credits.OUT)
    require(digest(ARCHIVE)==v['metadata']==read(RECORD)['sha256'])
    require(v['checksums']==c['checksums']==digest(voice.catalog.OUT))
    require(c['credits']==digest(credits.old.TARGET) and c['fma_metadata']==digest(RECORD))
    key=credits.old.base.key
    lookup=credits.old.recheck(return_credits=True)
    titles,train,val=credits.old.base.roster()
    require(set(lookup)==set(titles)==train|val and len(titles)==c['internal_sources'])
    names={key(row['name']) for entries in lookup.values() for row in entries}-{''}
    songs={key(t) for t in titles.values()}-{''}
    scope,labels=voice.catalog.catalog()
    raw,records={},{}
    with zipfile.ZipFile(ARCHIVE) as archive:
        def textfile(k):
            require(k in ('tracks','raw_tracks','genres'))
            return io.TextIOWrapper(archive.open('fma_metadata/'+k+'.csv'),encoding='utf-8')
        with textfile('genres') as stream:
            code,=[int(row['genre_id']) for row in csv.DictReader(stream) if row['title']=='Instrumental']
        require(code==v['genre_code'])
        with textfile('raw_tracks') as stream:
            for row in csv.DictReader(stream):
                k=int(row['track_id'])
                if k not in scope or k not in labels:
                    continue
                artist=int(row['artist_id'])
                url=row['license_url'].strip().replace('http://','https://')
                require(labels[k]==(artist,url) and k not in raw)
                raw[k]=(artist,key(row['artist_name']),key(row['track_title']),url,
                        voice.indicator(row['track_instrumental'].strip()),
                        bool(row['track_language_code'].strip()),bool(row['track_lyricist'].strip()))
        with textfile('tracks') as stream:
            rows=csv.reader(stream)
            header=list(zip(next(rows),next(rows),strict=True))
            pos=header.index(('track','genres_all'))
            aid=header.index(('artist','id'))
            require(next(rows)[0]=='track_id')
            for row in rows:
                k=int(row[0])
                if k not in raw:continue
                artist,artist_name,title,url,flag,lang,lyric=raw[k]
                require(k not in records and artist==int(row[aid]))
                all_genres=ast.literal_eval(row[pos])
                require(isinstance(all_genres,list) and all(type(z) is int for z in all_genres))
                records[k]=(artist,artist_name,title,url,(flag,code in all_genres,lang,lyric))
    require(records.keys()==raw.keys()==scope.keys()&labels.keys())
    return records,names,songs,c,v


def audit():
    records,names,songs,c,v=metadata_fields()
    report={}
    for rank,name in enumerate(voice.catalog.SIZES):
        pairs,proof=voice.catalog.load(name,rank,False)
        require(proof==read(voice.catalog.OUT)['subsets'][name]['proof'])
        times=Counter(pairs.values())
        fields=[]
        for k in pairs.keys()&records.keys():
            aid,n,t,url,indicators=records[k]
            flag=n in names or t in songs or times[pairs[k]]>1
            fields.append((aid,n,url,indicators,flag))
        require(len(fields)==c['subsets'][name]['metadata_ids'])
        require(sum(r[-1] for r in fields)==c['subsets'][name]['any_flagged_ids'])
        require(voice.describe([r[-2] for r in fields])==v['subsets'][name])
        report[name]=summarize(fields)
    return dict(scope='Metadata only. Intersections are descriptive counts, not a cohort or a licensing, '
                      'vocal-state, artist-identity or independence determination.',
                selected=None,read_audio=False,voice_sha256=digest(voice.OUT),credits_sha256=digest(credits.OUT),
                metadata=digest(ARCHIVE),subsets=report)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--create',action='store_true')
    create=p.parse_args().create
    data=audit()
    if create:save(OUT,data)
    require(read(OUT)==data)
    print(digest(OUT))
    for k,v in data['subsets'].items():
        print(k,[(z['tracks'],z['artist_ids'],z['name_keys']) for z in v.values()])
