"""Read only the FMA publisher's checksums lists. No extraction of MP3 members."""
import argparse
import bz2
from collections import defaultdict
import hashlib
import re
import struct
import zipfile
import zlib

from .common import D, digest, read, save
from .fma_directory import (CACHE, SIZES, SOURCE, URL, OUT as CENTRAL,
                            catalog, directory, get, members, require)
from scripts.v37.remote import check, now

OUT=D/'fma_checksums.json'


def metadata(name):
    rec=read(CENTRAL)['subsets'][name]['proof']
    data=(CACHE/(name+'.dir')).read_bytes()
    require(hashlib.sha256(data).hexdigest()==rec['sha256'])
    with directory(data,rec['directory_offset']) as z:
        listing=z.infolist()
        item=z.getinfo('fma_'+name+'/checksums')
        require(item==listing[1] and listing[0].filename=='fma_'+name+'/README.txt')
        require(item.flag_bits==0 and item.compress_type==zipfile.ZIP_BZIP2)
        bound=min(k.header_offset for k in listing if k.header_offset>item.header_offset)
        require(item.header_offset+30+len(item.filename)+item.compress_size<=bound)
        require(item.file_size==57*(len(listing)-2) and item.file_size<=7_000_000)
        return item,bound


def decode(data,item,bound):
    require(len(data)==bound-item.header_offset)
    a=struct.unpack('<4s5H3L2H',data[:30])
    require(a[0]==b'PK\x03\x04' and a[2]==0 and a[3]==item.compress_type)
    require(a[6:9]==(item.CRC,item.compress_size,item.file_size))
    require(data[30:30+a[9]]==item.filename.encode())
    raw=data[30+a[9]+a[10]:]
    require(len(raw)==item.compress_size)
    decoder=bz2.BZ2Decompressor()
    text=decoder.decompress(raw,max_length=item.file_size+1)
    require(decoder.eof and not decoder.unused_data and len(text)==item.file_size)
    require(zlib.crc32(text)==item.CRC)
    return text


def parse(text):
    records={}
    for line in text.decode('ascii').splitlines():
        m=re.fullmatch(r'([0-9a-f]{40}) [ *](\d{3})/(\d{6})\.mp3',line)
        require(m and m[2]==m[3][:3])
        k=int(m[3])
        require(k not in records)
        records[k]=m[1]
    return records


def load(name,rank,fetch):
    item,end=metadata(name)
    file=CACHE/(name+'.checksums-header-data')
    tag=CACHE/(name+'.checksums.json')
    entry=read(SOURCE)['head_only'][rank]
    require(entry['name']=='fma_'+name+'.zip')
    if fetch and not file.exists():
        blob=get(URL,entry,item.header_offset,end-1)
        decode(blob,item,end)
        check()
        with file.open('xb') as out:
            out.write(blob)
    raw=file.read_bytes()
    text=decode(raw,item,end)
    info=dict(name=item.filename,first_byte=item.header_offset,last_byte=end-1,archive_etag=entry['etag'],
              crc32=item.CRC,compressed_sha256=hashlib.sha256(raw).hexdigest(),
              text_sha256=hashlib.sha256(text).hexdigest())
    if fetch and not tag.exists():
        save(tag,dict(**info,at=now()))
    proof=read(tag)
    require(all(proof[k]==v for k,v in info.items()))
    if OUT.exists():
        prior=read(OUT)['subsets'][name]['proof']
        require(prior.keys()==proof.keys() and all(prior[k]==v for k,v in info.items()))
        proof=prior
    return parse(text),proof


def verify(fetch=False):
    check()
    scope,labels=catalog()
    details={}
    prev={}
    for rank,name in enumerate(SIZES):
        entries,proof=load(name,rank,fetch)
        require(set(entries)=={k for k,s in scope.items() if SIZES.index(s)<=rank})
        require(set(prev)<=set(entries))
        ids=set(entries)&set(labels)
        require(len(ids)==read(CENTRAL)['subsets'][name]['licensed_labels_in_both'])
        all_groups=defaultdict(set)
        tagged=defaultdict(set)
        for k,h in entries.items():
            all_groups[h].add(k)
            if k in ids:
                tagged[h].add(k)
        # Compare partitions, not just aggregate counts. Neither key authenticates decoded audio.
        info=read(CENTRAL)['subsets'][name]['proof']
        table,_=members((CACHE/(name+'.dir')).read_bytes(),info['directory_offset'],name,info['entries'])
        require(entries.keys()==table.keys())
        grouped=defaultdict(set)
        for k,pair in table.items():
            grouped[pair].add(k)
        require({frozenset(g) for g in grouped.values()}=={frozenset(g) for g in all_groups.values()})
        repeated=[g for g in tagged.values() if len(g)>1]
        compared=[all_groups[h] for h in tagged]
        summary=dict(catalog_size=len(entries),unique_digests=len(all_groups),tagged_ids=len(ids),
                     tagged_digests=len(tagged),repeated_entries=len(ids)-len(tagged),
                     repeated_groups=len(repeated),ids_in_repeated_groups=sum(map(len,repeated)),
                     cross_artist_groups=sum(len({labels[k][0] for k in g})>1 for g in repeated),
                     cross_allowed_license_groups=sum(len({labels[k][1] for k in g})>1 for g in repeated),
                     groups_also_outside_allowed_labels=sum(not g<=ids for g in compared),
                     ids_with_globally_unique_digest=sum(len(g)==1 for g in compared),
                     common_with_previous=len(prev),
                     different_digest_from_previous=sum(entries[k]!=v for k,v in prev.items()))
        print(name,summary,flush=True)
        details[name]=dict(proof=proof,summary=summary)
        prev=entries
    return dict(directory_sha256=digest(CENTRAL),subsets=details,
                scope='Publisher SHA-1 strings for MP3 files as distributed. Only the checksums text member and '
                      'its local header were read. No rehashing audio, listening, rights determination or assignment.')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--fetch-metadata',action='store_true')
    args=parser.parse_args()
    result=verify(args.fetch_metadata)
    if args.fetch_metadata and not OUT.exists():
        save(OUT,result)
    require(result==read(OUT))
    print('Verified',digest(OUT))
