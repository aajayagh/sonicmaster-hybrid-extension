"""Inventory public catalogs only. Do not request tracks, labels, score files or candidate rosters."""
import argparse
import csv
from collections import Counter
import hashlib
import json
import re
from . import catalog_recheck as original
from .common import D, LOCAL, check, digest, read, save
from .audit import require

ROOT=LOCAL.parent/'sources'
OUT=D/'r3_classical.json'
FILES=('musicnet-zen.json','musicnet-meta.csv','musicnet-reader.py','r3-musopen-archive.json',
       'urmp-readme.pdf','medley-two.json','musopen-pdm.html','musicnet-iclr.pdf')


def inputs():
    with (D/'source_checks.csv').open() as stream:
        listing=list(csv.DictReader(stream))
    def validated(name):
        entry,=[e for e in listing if e['id']==name]
        path=ROOT/name
        require(path.is_file() and not path.is_symlink() and str(path.stat().st_size)==entry['bytes'],
                'unverified catalog')
        require((ROOT/(name+'.url')).read_text().strip()==entry['url'] and
                entry['sha256']==digest(path),'catalog provenance')
        return entry['sha256']
    return {k:validated(k) for k in FILES}


def comparisons(music,collection,credits,titles):
    norm=original.base.key
    sources=Counter(norm(row['source']) for row in music)
    artists=Counter(norm(row['artist']) for row in collection)
    require('' not in sources and '' not in artists,'blank credit')
    shared=sorted(set(sources)&set(artists))
    # A collection name in the source column is not an individual recording ID or a performer.
    return dict(common_source_artist_labels=len(shared),
                musicnet_rows_at_intersection=sum(sources[k] for k in shared),
                musopen_rows_at_intersection=sum(artists[k] for k in shared),
                musicnet_exact_musopen=sources['musopen'],musicnet_exact_museopen=sources['museopen'],
                musopen_artist_rows_matching_known_credits=sum(artists[k] for k in credits),
                musicnet_source_rows_matching_known_credits=sum(sources[k] for k in credits),
                musopen_title_rows_matching_known_titles=sum(norm(row['title']) in titles for row in collection),
                musicnet_composition_rows_matching_known_titles=sum(norm(row['composition']) in titles for row in music))


def inspect():
    check()
    pins=inputs()
    music=read(ROOT/'musicnet-zen.json')
    medley=read(ROOT/'medley-two.json')
    require(str(music['id'])=='5120004' and music['metadata']['access_right']=='open','MusicNet record')
    require(str(medley['id'])=='1715175' and medley['metadata']['access_right']=='restricted','Medley release')
    info,=[f for f in music['files'] if f['key']=='musicnet_metadata.csv']
    path=ROOT/'musicnet-meta.csv'
    require(path.stat().st_size==info['size'] and info['checksum']=='md5:'+hashlib.md5(
            path.read_bytes(),usedforsecurity=False).hexdigest(),'published metadata checksum')
    with path.open() as f:
        csv_data=csv.DictReader(f)
        fields=csv_data.fieldnames
        rows=list(csv_data)
    require(len(rows)==len({x['id'] for x in rows})==330,'MusicNet pool')
    require(not {'channels','sample_rate','license','sha1','md5','performer'}.intersection(fields),
            'new technical metadata has appeared')
    archive=read(ROOT/'r3-musopen-archive.json')
    require(archive['metadata']['identifier']=='MusopenCollectionAsFlac','Musopen identifier')
    files=[r for r in archive['files'] if r['format']=='Flac']
    require(all(item['source']=='original' and item['name'].lower().endswith('.flac')
                and re.fullmatch('[0-9a-f]{40}',item['sha1']) and re.fullmatch('[0-9a-f]{32}',item['md5'])
                for item in files),'FLAC entries')
    require(all(not {'channels','sample_rate','licenseurl'}.intersection(item) for item in files),
            'per-track fields changed')
    lookup=original.recheck(return_credits=True)
    titles,train,val=original.base.roster()
    require(set(lookup)==set(titles)==train|val,'development record list')
    norm=original.base.key
    names={norm(entry['name']) for group in lookup.values() for entry in group}-{''}
    song_titles={norm(t) for t in titles.values()}-{''}
    return dict(pins=pins,scope='Read-only catalog comparison. Exact label overlap does not identify recordings.',
        internal=dict(train=len(train),development=len(val),credits_mapped=sum(bool(v) for v in lookup.values())),
        musicnet=dict(rows=len(rows),fields=fields,record_license=music['metadata']['license']['id'],
                      distinct_source_labels=len({norm(q['source']) for q in rows}),
                      distinct_composition_labels=len({norm(q['composition']) for q in rows}),
                      solo_piano=sum(q['ensemble']=='Solo Piano' for q in rows),
                      at_least_30s=sum(int(q['seconds'])>=30 for q in rows)),
        musopen=dict(flac=len(files),distinct_md5=len({q['md5'] for q in files}),
                     distinct_sha1=len({q['sha1'] for q in files}),collection_mark=archive['metadata']['licenseurl'],
                     credits_descending=sorted(Counter(norm(q['artist']) for q in files).values(),reverse=True)),
        flags=comparisons(rows,files,names,song_titles),medley2=medley['metadata']['access_right'],
        audio_opened=False,selected=False,metrics_evaluated=False)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--check',action='store_true')
    args=ap.parse_args()
    data=inspect()
    if not args.check and not OUT.exists():
        save(OUT,data)
    require(data==read(OUT),'catalog drift')
    print(digest(OUT),data['internal'],data['musicnet'],data['musopen'],data['flags'])
