"""Inspect only bytes 0 through 41 (marker and mandatory STREAMINFO) for the complete Musopen index."""
import argparse
from collections import Counter
from datetime import datetime
import hashlib
import json
from urllib.parse import quote,urljoin,urlsplit
import requests

from scripts.v37.remote import check,now
from .aam_format import format_fields
from .audit import require
from .common import LOCAL,D,read,save,digest

CACHE=LOCAL.parent/'screening/musopen-format'
INDEX=LOCAL.parent/'sources/r3-musopen-archive.json'
PREVIOUS=D/'r3_classical.json'
OUT=D/'musopen_format.json'
COLLECTION='MusopenCollectionAsFlac'


def rows():
    check()
    require(digest(INDEX)==read(PREVIOUS)['pins'][INDEX.name],'metadata binding')
    listing=read(INDEX)
    require(listing['metadata']['identifier']==COLLECTION,'collection')
    files=sorted((r for r in listing['files'] if r['source']=='original' and r['name'].endswith('.flac')),
                 key=lambda r:r['name'])
    require(len(files)==len({r['sha1'] for r in files})==len({r['name'] for r in files})==145,'catalog coverage')
    require(all(r['format']=='Flac' for r in files),'file type')
    return files


def request_header(row):
    path=quote(row['name'],safe='/')
    require('..' not in path.split('/') and not path.startswith('/'),'path')
    url='https://archive.org/download/'+COLLECTION+'/'+path
    for _ in range(4):
        check()
        parsed=urlsplit(url)
        require(parsed.scheme=='https' and (parsed.hostname=='archive.org' or parsed.hostname.endswith('.archive.org'))
                and not parsed.username and not parsed.password and parsed.path.endswith('/'+COLLECTION+'/'+path),
                'unrecognized destination')
        with requests.get(url,headers={'Range':'bytes=0-41','Accept-Encoding':'identity'},timeout=12,
                          stream=True,allow_redirects=False) as response:
            if response.is_redirect:
                url=urljoin(url,response.headers['Location'])
                continue
            require(response.status_code==206 and response.headers['Content-Range']==f"bytes 0-41/{int(row['size'])}"
                    and int(response.headers.get('Content-Length','42'))==42
                    and response.headers.get('Content-Encoding','identity')=='identity','range not satisfied')
            header=response.raw.read(42)
            parse(header)
            return header
    raise ValueError('redirect limit')


def parse(header):
    require(len(header)==42,'wrong metadata size')
    fields=format_fields(header[:26])
    checksum=header[26:]
    return fields,checksum if any(checksum) else None


def verified(row,fetch):
    check()
    name=row['sha1']
    require(len(name)==40 and all(c in 'abcdef0123456789' for c in name),'identifier')
    dest=CACHE/(name+'.json')
    if not dest.exists() and fetch:
        raw=request_header(row)
        save(dest,dict(time=now(),status=206,file_sha1=name,size=int(row['size']),streaminfo=raw.hex(),
                       sha256=hashlib.sha256(raw).hexdigest()))
    require(dest.is_file() and not dest.is_symlink(),'missing or linked receipt')
    item=read(dest)
    require(item['file_sha1']==name and item['size']==int(row['size']) and item['status']==206,'receipt')
    require(datetime.fromisoformat(item['time']).tzinfo is not None,'timestamp')
    data=bytes.fromhex(item['streaminfo'])
    require(hashlib.sha256(data).hexdigest()==item['sha256'],'header digest')
    fields,checksum=parse(data)
    return fields,checksum,item['sha256']


def report(fetch=False):
    files=rows()
    digests={}
    formats=Counter()
    credits=set()
    complete=Counter()
    missing=long_enough=0
    for row in files:
        fields,checksum,sha=verified(row,fetch)
        digests[row['sha1']]=sha
        rate=fields['sample_rate']
        key=(fields['channels'],rate,fields['bits'])
        formats[key]+=1
        if fields['samples_per_channel']>=30*rate:
            long_enough+=1
            credits.add(row['artist'])
        if checksum is None:
            missing+=1
        else:
            complete[checksum]+=1
    fingerprint=hashlib.sha256(json.dumps(digests,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    return dict(parent=digest(PREVIOUS),catalog=digest(INDEX),collection=COLLECTION,
                header_count=len(files),range='bytes=0-41',status=206,header_index_sha256=fingerprint,
                formats=[dict(channels=c,sample_rate=r,bits=d,count=n) for (c,r,d),n in sorted(formats.items())],
                at_least_30_seconds=long_enough,credit_labels_at_least_30s=len(credits),
                declared_pcm_md5=dict(missing=missing,unique=len(complete),
                                       entries_in_repeated_groups=sum(v for v in complete.values() if v>1)),
                scope='Metadata only. No audio frame, decoded checksum, stereo content check, permission, cohort, degradation or score.')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--fetch',action='store_true',help='Retrieve missing 42-byte metadata responses only.')
    args=parser.parse_args()
    out=report(args.fetch)
    if not OUT.exists():
        save(OUT,out)
    require(read(OUT)==out,'changed report')
    print(out)
