"""Inspect AAM release metadata and ZIP64 directories only. Never fetch an audio member."""
import argparse
from collections import Counter
import hashlib
import re
import struct
from urllib.parse import urlsplit
from zipfile import ZipFile
import requests

from scripts.v37.remote import check,now
from .common import D,LOCAL,digest,read,save
from .fma_directory import bounds,directory

ROOT=LOCAL.parent/'sources'
RELEASE=ROOT/'aam-release'
OUT=D/'aam_directory.json'
URL='https://zenodo.org/records/5794629/files/'
PIN='7c059e3645608c4d7939d86625aaf50c68818360d1580bad8c3232f5ae55f3f6'


def require(ok):
    if not ok:
        raise ValueError('Unverified AAM metadata range')


def get(item,first,last):
    size=item['size']
    name=item['key']
    check()
    require(re.fullmatch(r'\d{4}-\d{4}-audio-mixes\.zip',name) and 0<=first<=last<size)
    require(last-first<160000 and first>=size-160000)
    with requests.get(URL+name,headers={'Range':f'bytes={first}-{last}','Accept-Encoding':'identity'},
                      stream=True,timeout=45) as reply:
        require(reply.status_code==206 and urlsplit(reply.url).scheme=='https')
        require(reply.headers.get('Content-Range')==f'bytes {first}-{last}/{size}')
        require(reply.headers.get('Content-Encoding','identity')=='identity')
        body=reply.raw.read(last-first+2)
        require(len(body)==last-first+1)
        return body


def load(item,fetch):
    size=item['size']
    base=ROOT/('aam-mix-index-'+item['key'][:4])
    dst=base.with_suffix('.dir')
    stamp=base.with_suffix('.json')
    if fetch and not dst.exists():
        tiny=base.with_suffix('.eocd')
        if not tiny.exists():
            end=get(item,size-22,size-1)
            require(len(end)==22 and end.startswith(b'PK\x05\x06') and end[-2:]==b'\0\0')
            check()
            with tiny.open('xb') as handle:handle.write(end)
        end=tiny.read_bytes()
        require(len(end)==22 and struct.unpack('<4s4H2LH',end)[-1]==0)
        footer=get(item,size-98,size-23)+end
        count,n,offset=bounds(footer,size)
        require(count==1000 and n<=150000)
        body=get(item,offset,size-99)
        require(len(body)==n and body[:4]==b'PK\x01\x02')
        check()
        with dst.open('xb') as f:f.write(body+footer)
        save(stamp,dict(name=item['key'],sha256=digest(dst),time=now(),offset=offset,bytes=n+98,
                        publisher_checksum=item['checksum'],full_length=size,status=[206,206,206]))
    data=dst.read_bytes()
    count,n,offset=bounds(data[-98:],size)
    info=read(stamp)
    require(count==1000 and info['name']==item['key'] and info['sha256']==digest(dst))
    require(info['bytes']==len(data)==n+98 and info['offset']==offset and info['full_length']==size)
    require(info['publisher_checksum']==item['checksum'] and info['status']==[206]*3)
    with directory(data,offset) as archive:
        items=archive.infolist()
        require(len(items)==count==len({t.filename for t in items}))
        require(all(0<=t.header_offset<offset and t.file_size>0 and 0<t.compress_size<offset
                    and not t.flag_bits&1 and not t.is_dir() for t in items))
    return items,info


def audit(fetch=False):
    check()
    require(digest(RELEASE)==PIN)
    data=read(RELEASE)
    require(data['doi']=='10.5281/zenodo.5794629' and data['metadata']['version']=='v1.1.0')
    require(data['metadata']['license']['id']=='cc-by-4.0')
    info,=[t for t in data['files'] if t['key']=='info.zip']
    archive=ROOT/'aam-meta-info.zip'
    require(archive.stat().st_size==info['size'] and
            'md5:'+hashlib.md5(archive.read_bytes()).hexdigest()==info['checksum'])
    with ZipFile(archive) as z:
        labels=sorted(k for k in z.namelist() if k.endswith(('.conf','.txt')))
        require(len(labels)==4 and 'instruments.txt' in labels)
        text={k:hashlib.sha256(z.read(k)).hexdigest() for k in labels}
    parts=sorted((t for t in data['files'] if t['key'].endswith('-audio-mixes.zip')),key=lambda x:x['key'])
    require(len(parts)==3)
    records={}
    members=set()
    repeated=Counter()
    for j,t in enumerate(parts):
        low,high=1+j*1000,(j+1)*1000
        require(t['key']==f'{low:04d}-{high:04d}-audio-mixes.zip')
        entries,meta=load(t,fetch)
        names={v.filename for v in entries}
        require(names=={f'{k:04d}_mix.flac' for k in range(low,high+1)} and members.isdisjoint(names))
        members.update(names)
        repeated.update((v.file_size,v.CRC) for v in entries)
        records[t['key']]=dict(directory=meta,entries=len(entries),stored=sum(
            v.compress_type==0 and v.compress_size==v.file_size for v in entries))
    return dict(stage='metadata_only',release=PIN,declared_license=data['metadata']['license']['id'],
                config_zip=digest(archive),text_members=text,parts=records,files=len(members),
                files_in_shared_size_crc_groups=sum(k for k in repeated.values() if k>1),
                selected=None,audio_frames_read=False,
                caveat='Central directories and configuration text only. File size and CRC are weak identity checks. '
                       'No assessment of the musical content, actual channel separation, rights or cohort membership.')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--create',action='store_true')
    op=p.parse_args()
    data=audit(op.create)
    if op.create:save(OUT,data)
    require(read(OUT)==data)
    print(digest(OUT),data['files'],data['files_in_shared_size_crc_groups'])
