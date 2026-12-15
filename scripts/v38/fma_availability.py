"""Cross-check archive-level coverage. Never download audio, sample a cohort or score tracks."""
import argparse
import csv
import hashlib
import io
import zipfile

from .fma_catalog import ARCHIVE,RECORD,SRC
from .common import D,read,save
from scripts.v37.remote import check

OUT=D/'fma_availability.json'
SIZES=('small','medium','large')
URLS=('https://creativecommons.org/licenses/by/4.0/','https://creativecommons.org/publicdomain/zero/1.0/')


def catalog():
    check()
    with ARCHIVE.open('rb') as f:
        metadata_hash=hashlib.file_digest(f,'sha256').hexdigest()
    assert metadata_hash==read(RECORD)['sha256']
    csv.field_size_limit(3_000_000)
    rows={}
    coverage={}
    with zipfile.ZipFile(ARCHIVE) as archive:
        with io.TextIOWrapper(archive.open('fma_metadata/raw_tracks.csv'),encoding='utf-8') as raw:
            for r in csv.DictReader(raw):
                label=r['license_url'].strip().replace('http://','https://')
                if label not in URLS or not r['artist_id'] or not r['track_id']:
                    continue
                idx=int(r['track_id'])
                assert idx not in rows
                rows[idx]=(int(r['artist_id']),label)
        with io.TextIOWrapper(archive.open('fma_metadata/tracks.csv'),encoding='utf-8') as table:
            data=csv.reader(table)
            fields=list(zip(next(data),next(data)))
            assert next(data)[0]=='track_id'
            artist=fields.index(('artist','id'))
            subset=fields.index(('set','subset'))
            for line in data:
                idx=int(line[0])
                assert idx not in coverage and line[subset] in SIZES
                coverage[idx]=(int(line[artist]),line[subset])
    for link in URLS:
        assert sum(row[1]==link for row in rows.values())==read(RECORD)['counts'][link]['distinct_track_ids']
    result={}
    for rank,name in enumerate(SIZES):
        included={idx:aid for idx,(aid,tag) in coverage.items() if SIZES.index(tag)<=rank}
        eligible=[rows[idx] for idx,aid in included.items() if idx in rows and rows[idx][0]==aid]
        result[name]=dict(roster=len(included),artist_id_conflicts=sum(idx in rows and rows[idx][0]!=aid
                          for idx,aid in included.items()),unique_tracks=len(eligible),
                          distinct_artist_ids=len({aid for aid,_ in eligible}),
                          by_url={url:sum(label==url for _,label in eligible) for url in URLS})
    assert [v['roster'] for v in result.values()]==[8000,25000,106574]
    return dict(zip_metadata_sha256=metadata_hash,subsets=result,raw_missing_in_processed=len(rows.keys()-coverage.keys()))


def check_headers(items):
    assert len(items)==4
    for size,row in zip((*SIZES,'full'),items,strict=True):
        assert row['name']=='fma_'+size+'.zip'
        assert row['http']==200 and row['bytes_read']==0 and int(row['length'])>0
        assert row['accept_ranges']=='bytes'
        assert all(k in row for k in ('at','last_modified','etag'))


def main():
    arg=argparse.ArgumentParser()
    arg.add_argument('--create',action='store_true')
    opts=arg.parse_args()
    check()
    current=catalog()
    if opts.create:
        headers=read(SRC.parent/'screening/fma_head_20261215.json')
        check_headers(headers)
        save(OUT,dict(metadata=current,base_url='https://os.unil.cloud.switch.ch/fma/',head_only=headers,
                      scope='Catalog labels and historical HTTP HEAD only. No archive member, recording, rights or cohort verified.'))
    prior=read(OUT)
    assert prior['metadata']==current
    check_headers(prior['head_only'])
    for label,item in current['subsets'].items():
        print(label,item)
    print('Unmatched in processed catalog',current['raw_missing_in_processed'])


if __name__=='__main__':
    main()
