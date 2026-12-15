"""Count discrepancies in catalog fields. No selection, waveform access or model execution."""
import argparse
import ast
from collections import Counter
import csv
import hashlib
import io
from pathlib import Path
import subprocess
import zipfile

from scripts.v37.remote import check
from . import fma_checksums as catalog
from .common import BASE, D, digest, read, save
from .fma_directory import ARCHIVE, RECORD, URLS, require

OUT=D/'fma_voice_fields.json'
NOTEBOOK=BASE/'.git/v38/sources/fma-vocal-creation.ipynb'
SOURCE='ab32b2d456e461b6bbc188d666caf2eabefa2f31'


def indicator(value):
    require(value in ('0','1'))
    return value=='1'


def verify_generator():
    repo=BASE.parent/'sc203-ag-v26/ext/SonicMaster'
    data=subprocess.check_output(['git','-C',str(repo),'show',SOURCE+':dataset_scripts/degrade_final_chunks.py'])
    h=hashlib.sha256(data).hexdigest()
    require(h=='c3a067e3004e717875e04ba813b60aaa735b0c12c523118ce89043e6ee367e5b')
    require(b'if vocalinst=="vocal":' in data and b"if group=='EQ' and vocal_enable==False:" in data)
    require(digest(NOTEBOOK)=='63a091cb6941c6bd153ffbeac1e7620d4815496c5958122c6bfa2d6ca0dd4a52')
    code=''.join(read(NOTEBOOK)['cells'][12]['source'])
    columns=ast.literal_eval(ast.parse(code).body[0].value)
    require('track_instrumental' in columns and 'tracks.drop(drop' in code)
    return dict(sonicmaster_revision=SOURCE,sonicmaster_generation_sha256=h,
                fma_creation_sha256=digest(NOTEBOOK),raw_indicator_dropped=True)


def describe(records):
    """Summarize both directions without assigning ground truth from either field."""
    bins=Counter()
    for flag,genre,language,lyricist in records:
        require(all(isinstance(x,bool) for x in (flag,genre,language,lyricist)))
        bins['both' if flag and genre else 'flag_only' if flag else 'genre_only' if genre else 'neither']+=1
        if language:
            bins['language_present']+=1
        if lyricist:
            bins['lyricist_present']+=1
        if (flag or genre) and (language or lyricist):
            bins['instrumental_with_language_or_lyricist']+=1
        if not any((flag,genre,language,lyricist)):
            bins['none_of_the_four']+=1
    keys=('both','flag_only','genre_only','neither','language_present','lyricist_present',
          'instrumental_with_language_or_lyricist','none_of_the_four')
    require(sum(bins[k] for k in keys[:4])==len(records))
    return dict(total=len(records),**{k:bins[k] for k in keys})


def audit():
    check()
    refs=verify_generator()
    require(digest(ARCHIVE)==read(RECORD)['sha256'])
    scope,labels=catalog.catalog()
    old=read(catalog.OUT)
    csv.field_size_limit(3000000)
    raw={}
    groups={}
    with zipfile.ZipFile(ARCHIVE) as archive:
        def textfile(k):
            return io.TextIOWrapper(archive.open('fma_metadata/'+k+'.csv'),encoding='utf-8')
        with textfile('genres') as stream:
            code,=[int(row['genre_id']) for row in csv.DictReader(stream) if row['title']=='Instrumental']
        with textfile('raw_tracks') as stream:
            for row in csv.DictReader(stream):
                idx=int(row['track_id'])
                if idx not in labels or idx not in scope:
                    continue
                require(idx not in raw and row['license_url'].strip().replace('http://','https://') in URLS)
                raw[idx]=(indicator(row['track_instrumental'].strip()),bool(row['track_language_code'].strip()),
                          bool(row['track_lyricist'].strip()))
        with textfile('tracks') as stream:
            reader=csv.reader(stream)
            names=list(zip(next(reader),next(reader),strict=True))
            require(next(reader)[0]=='track_id' and ('track','instrumental') not in names)
            field=names.index(('track','genres_all'))
            for row in reader:
                idx=int(row[0])
                if idx not in raw:
                    continue
                ids=ast.literal_eval(row[field])
                require(isinstance(ids,list) and all(type(x) is int for x in ids))
                flag,language,lyricist=raw[idx]
                require(idx not in groups)
                groups[idx]=(flag,code in ids,language,lyricist)
    require(groups.keys()==raw.keys()==scope.keys()&labels.keys())
    summary={}
    for i,name in enumerate(catalog.SIZES):
        entries,proof=catalog.load(name,i,False)
        require(proof==old['subsets'][name]['proof'])
        ids=entries.keys()&groups.keys()
        require(len(ids)==old['subsets'][name]['summary']['tagged_ids'])
        summary[name]=describe([groups[k] for k in ids])
    return dict(stage='metadata_only',sources=refs,metadata=digest(ARCHIVE),checksums=digest(catalog.OUT),
                genre='Instrumental',genre_code=code,subsets=summary,selected=None,read_audio=False,
                caveat='Fields and genres may be incomplete or refer to entire tracks. No vocal state, '
                       'rights, disjointness, cohort membership or score is inferred.')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--create',action='store_true')
    create=p.parse_args().create
    result=audit()
    if create:
        save(OUT,result)
    require(read(OUT)==result)
    print('Metadata',digest(OUT),result['subsets'])
