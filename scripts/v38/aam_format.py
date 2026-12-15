"""Read only ZIP local headers and the fixed FLAC stream format fields. Never fetch a frame."""
import argparse
from collections import Counter
import struct
from urllib.parse import urlsplit
import requests

from .aam_directory import ROOT,URL,RELEASE,OUT as DIRECTORY,audit,load,require
from .common import D,LOCAL,digest,read,save
from scripts.v37.remote import check,now

CACHE=LOCAL.parent/'screening/aam-format'
OUT=D/'aam_format.json'


def format_fields(raw):
    # Exclude the 16-byte MD5 and everything following it.
    require(len(raw)==26 and raw[:4]==b'fLaC' and raw[4]&127==0)
    require(int.from_bytes(raw[5:8],'big')==34)
    bits=int.from_bytes(raw[18:26],'big')
    rate=bits>>44
    channels=1+((bits>>41)&7)
    depth=1+((bits>>36)&31)
    samples=bits&((1<<36)-1)
    require(0<rate<=655350 and 4<=depth<=32 and samples>0)
    return dict(sample_rate=rate,channels=channels,bits=depth,samples_per_channel=samples)


def location(member,raw):
    require(len(raw)==30 and member.compress_type==0 and member.compress_size==member.file_size)
    fields=struct.unpack('<4s5H3I2H',raw)
    require(fields[0]==b'PK\x03\x04' and fields[2]==member.flag_bits and not fields[2]&1)
    require(fields[3]==0 and fields[9]==len(member.filename.encode('ascii')))
    require(fields[10]<=4096 and member.file_size>42)
    if not fields[2]&8:
        require(fields[6]==member.CRC and fields[7]==fields[8]==member.file_size)
    return member.header_offset+30+fields[9]+fields[10]


def block(item,start,n):
    check()
    require(n in (26,30) and 0<=start<item['size']-n)
    end=start+n-1
    with requests.get(URL+item['key'],headers={'Range':f'bytes={start}-{end}','Accept-Encoding':'identity'},
                      stream=True,timeout=40) as r:
        require(r.status_code==206 and urlsplit(r.url).scheme=='https')
        require(r.headers.get('Content-Range')==f"bytes {start}-{end}/{item['size']}")
        require(r.headers.get('Content-Encoding','identity')=='identity')
        require(int(r.headers.get('Content-Length',n))==n)
        data=r.raw.read(n)
        require(len(data)==n)
        return data


def read_fields(item,member,limit,fetch):
    cache=CACHE/(member.filename+'.header')
    receipt=CACHE/(member.filename+'.json')
    if fetch and not cache.exists():
        check()
        local=block(item,member.header_offset,30)
        start=location(member,local)
        require(start+member.file_size<=limit)
        raw=block(item,start,26)
        format_fields(raw)
        check()
        CACHE.mkdir(mode=0o700,parents=True,exist_ok=True)
        with cache.open('xb') as f:f.write(local+raw)
        save(receipt,dict(sha256=digest(cache),time=now(),status=[206,206]))
    data=cache.read_bytes()
    proof=read(receipt)
    require(proof['sha256']==digest(cache) and proof['status']==[206,206])
    start=location(member,data[:30])
    require(start+member.file_size<=limit)
    return dict(**proof,local_header=[member.header_offset,member.header_offset+29],
                flac_metadata=[start,start+25],**format_fields(data[30:]))


def inspect(fetch=False):
    check()
    require(read(DIRECTORY)==audit())
    cases={}
    counts=Counter()
    for item in sorted(read(RELEASE)['files'],key=lambda row:row['key']):
        if not item['key'].endswith('-audio-mixes.zip'):
            continue
        entries,meta=load(item,False)
        entries.sort(key=lambda m:m.header_offset)
        for i in (0,len(entries)-1):
            edge=entries[i+1].header_offset if i+1<len(entries) else meta['offset']
            case=read_fields(item,entries[i],edge,fetch)
            cases[entries[i].filename]=case
            counts[f"{case['channels']}ch_{case['sample_rate']}Hz_{case['bits']}bit"]+=1
    require(len(cases)==6)
    return dict(stage='metadata_only',directory=digest(DIRECTORY),positions='First and last local header in each archive',
                cases=cases,declared_formats=dict(counts),decoded_audio=False,frame_bytes=0,selected=None,
                caveat='A channel count cannot establish spatial variation. These six fixed positions do not '
                       'certify the remainder of the archive. Never infer voice status, rights or eligibility.')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--create',action='store_true')
    args=p.parse_args()
    data=inspect(args.create)
    if args.create:save(OUT,data)
    require(read(OUT)==data)
    print(digest(OUT),data['declared_formats'])
