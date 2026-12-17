"""Compare Musopen archive editions without reading a local header or an audio stream."""
import argparse
from collections import Counter
import csv
import hashlib
from pathlib import PurePosixPath
import struct
import unicodedata
import zipfile

from . import catalog_recheck as old, musopen_format
from .audit import require
from .common import D, check, digest, read, save
from .voice_catalog import DirectoryOnly

PRIVATE=old.SOURCE.parent/'screening/dvd-r35'
REPORT=D/'musopen_editions.json'
ITEMS={0:'MusopenKickstarterRecordingsLossless',2:'musopen-lossless-dvd',
       3:'musopen-lossless-dvd-flac',4:'musopen-dvd-in-lossless-flac-format'}
MOD=2**32


def directory(raw,info):
    """Verify the exact suffix. Two early catalogs wrap the 32-bit directory offset once."""
    start,total=info['start'],info['size']
    size,count=info['directory_bytes'],info['entries']
    require(len(raw)+start==total and hashlib.sha256(raw).hexdigest()==info['sha256'],
            'catalog fingerprint')
    sig,d,n,a,b,declared,position,comment=struct.unpack('<4s4H2IH',raw[-22:])
    require(sig==b'PK\x05\x06' and d==n==comment==0 and a==b==count and declared==size,
            'end record')
    wide=position==MOD-1
    if wide:
        marker,disk,p,disks=struct.unpack('<4sIQI',raw[-42:-22])
        vals=struct.unpack('<4sQ2H2I4Q',raw[-98:-42])
        require((marker,disk,p,disks)==(b'PK\x06\x07',0,total-98,1) and
                vals[:2]==(b'PK\x06\x06',44) and vals[4:]==(0,0,count,count,size,start),
                'extended records')
    else:
        require(position+MOD==start and MOD<start<2*MOD,'wrapped position')
    right=total
    for length,packet in zip(([22,20,56,size] if wide else [22,size]),info['requests'],strict=True):
        left=right-length
        require(packet['status']==206 and packet['range']==f'bytes {left}-{right-1}/{total}' and
                packet['sha256']==hashlib.sha256(raw[left-start:right-start]).hexdigest(),'range')
        right=left
    require(right==start and raw[:4]==b'PK\x01\x02','metadata boundary')
    with zipfile.ZipFile(DirectoryOnly(raw,start)) as stream:
        entries=stream.infolist()
        require(stream.start_dir==start and len(entries)==count==len({r.filename for r in entries}),
                'directory coverage')
    offset=0
    limit=0
    paths=[]
    for item in entries:
        path=PurePosixPath(item.filename)
        require(not path.is_absolute() and '..' not in path.parts and not (item.flag_bits & 1),'unsafe path')
        # For legacy archives the standard reader adds a constant offset. Use only low bits.
        current=item.header_offset if wide else (item.header_offset%MOD)+offset
        if not wide and current<limit:
            current+=MOD
            offset+=MOD
        require(limit<=current<start and current+30+item.compress_size<=start,'member bounds')
        limit=current+30+item.compress_size
        if not item.is_dir() and path.parts[0]!='__MACOSX' and not path.name.startswith('.'):
            require(path.suffix==('.flac' if wide else '.m4a') and item.file_size>0,'unknown content')
            paths.append(item)
    require(offset==(0 if wide else MOD),'position sequence')
    return paths


def title(item,fold=False):
    label=item.filename
    if not item.flag_bits&2048:
        label=label.encode('cp437').decode('utf-8')
    p=PurePosixPath(unicodedata.normalize('NFC',label))
    dirs=p.parts[1:-1]
    if fold:
        dirs=[v.rstrip(' _') for v in dirs]
    return '/'.join((*dirs,p.stem))


def match(left,right):
    counts={}
    for fold,key in ((False,'exact_stems'),(True,'trimmed_folder_stems')):
        a,b=[{title(r,fold) for r in rows} for rows in (left,right)]
        require(len(a)==len(left) and len(b)==len(right),'title collision')
        counts[key]=len(a&b)
    return counts


def inspect():
    check()
    old.validate_sources()
    with (D/'source_checks.csv').open(newline='') as stream:
        ledger={r['id']:r for r in csv.DictReader(stream)}
    inputs,tracks,archives={},{},{}
    for i,label in ITEMS.items():
        key=f'r35-archive{i}.json'
        path=old.SOURCE/key
        obj=read(path)
        meta=obj['metadata']
        require(meta['identifier']==label and ledger[key]['url']=='https://archive.org/metadata/'+label
                and digest(path)==ledger[key]['sha256'],'catalog source')
        rows=[r for r in obj['files'] if r['source']=='original']
        item=inputs[label]=dict(catalog=digest(path),mark=meta['licenseurl'],date=meta['publicdate'][:10])
        if i==4:
            listing=[r for r in rows if r['name'].endswith('.flac')]
            continue
        archive,=[r for r in rows if r['format']=='ZIP']
        raw=PRIVATE/f'dvd-{i}.dir'
        receipt=raw.with_suffix('.json')
        cap=read(receipt)
        archives[i]={k:archive[k] for k in ('size','md5','sha1','filecount')}
        require(int(archive['size'])==cap['size'],'archive length')
        tracks[i]=directory(raw.read_bytes(),cap)
        require(len(tracks[i])==145,'media count')
        item.update(package=archives[i],directory_sha=digest(raw),ranges_sha=digest(receipt),
                    request_bytes=raw.stat().st_size,entries=cap['entries'],media=len(tracks[i]),
                    folders=len({str(PurePosixPath(r.filename).parent) for r in tracks[i]}))
    require(archives[0]==archives[2] and inputs[ITEMS[0]]['directory_sha']==inputs[ITEMS[2]]['directory_sha']
            and inputs[ITEMS[0]]['mark']!=inputs[ITEMS[2]]['mark'],'original editions')
    crc=Counter((r.file_size,r.CRC) for r in tracks[3])
    require(len(crc)==len(tracks[3]),'ambiguous zip signature')
    def overlap(rows):
        signatures=Counter((int(r['size']),int(r['crc32'],16)) for r in rows)
        require(len(signatures)==len(rows),'ambiguous listing')
        return dict(files=len(rows),byte_length_crc32=sum((crc&signatures).values()))
    earlier=musopen_format.rows()
    return dict(inputs=inputs,stems=match(tracks[0],tracks[3]),
                zip_vs_listing=overlap(listing),zip_vs_previous=overlap(earlier),
                previous_catalog=digest(musopen_format.INDEX),
                scope='Catalog and directory metadata only. No rights clearance, media access or R3 selection.')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    result=inspect()
    if not args.check:
        require(not REPORT.exists(),'receipt exists')
        save(REPORT,result)
    require(read(REPORT)==result,'record drift')
    print(digest(REPORT),result['stems'],result['zip_vs_listing'],result['zip_vs_previous'])
