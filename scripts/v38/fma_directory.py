"""FMA ZIP64 directory metadata only. Never open, select or extract recordings."""
import argparse
import csv
import hashlib
import io
from pathlib import PurePosixPath
import re
import struct
import zipfile

from .common import D, digest, read, save
from .fma_catalog import ARCHIVE, RECORD, SRC
from .fma_availability import SIZES, URLS
from scripts.v37.remote import check, now

SOURCE=D/'fma_availability.json'
OUT=D/'fma_directory.json'
CACHE=SRC.parent/'screening'/'fma-zip64'
URL='https://os.unil.cloud.switch.ch/fma/'


def require(value):
    if not value:
        raise ValueError('Invalid or unverified FMA directory')


def get(site,entry,a,b):
    import requests
    check()
    require(site==URL and entry['name'] in {'fma_'+s+'.zip' for s in (*SIZES,'full')})
    require(0<=a<=b<int(entry['length']) and b-a<12_000_000)
    span=f'{a}-{b}'
    headers={'If-Match':entry['etag'],'Range':'bytes='+span,'Accept-Encoding':'identity'}
    with requests.get(site+entry['name'],headers=headers,stream=True,allow_redirects=False,timeout=(12,60)) as r:
        require(r.status_code==206 and r.headers.get('Content-Range')=='bytes '+span+'/'+entry['length'])
        require(r.headers.get('ETag')==entry['etag'] and r.headers.get('Content-Encoding','identity')=='identity')
        raw=r.raw.read(b-a+2)
        require(len(raw)==b-a+1)
        return raw


def bounds(footer,length):
    # With no comment, ZIP64 end, locator and ordinary end occupy exactly 56+20+22 bytes.
    require(len(footer)==98)
    end=struct.unpack('<4s4H2LH',footer[-22:])
    require(end[0]==b'PK\x05\x06' and end[1:3]==(0,0) and end[-1]==0)
    require(struct.unpack('<4sLQL',footer[56:76])==(b'PK\x06\x07',0,length-98,1))
    z=struct.unpack('<4sQ2H2L4Q',footer[:56])
    require(z[0]==b'PK\x06\x06' and z[1]==44 and z[4:6]==(0,0) and z[6]==z[7])
    count,size,offset=z[7:]
    require(0<count<=110000 and 0<size<12_000_000 and offset>0 and offset+size==length-98)
    require(end[3]==end[4]==min(count,65535))
    require(end[5]==size and end[6]==min(offset,0xffffffff))
    return count,size,offset


def fetch(name,entry):
    check()
    length=int(entry['length'])
    footer=get(URL,entry,length-98,length-1)
    count,size,offset=bounds(footer,length)
    directory=get(URL,entry,offset,length-99)
    require(len(directory)==size and directory[:4]==b'PK\x01\x02')
    check()
    CACHE.mkdir(parents=True,mode=0o700,exist_ok=True)
    path=CACHE/(name+'.dir')
    if path.exists():
        require(path.read_bytes()==directory+footer)
    else:
        with path.open('xb') as f:
            f.write(directory+footer)
    save(CACHE/(name+'.json'),dict(name=name,at=now(),etag=entry['etag'],length=length,
          directory_offset=offset,directory_bytes=size,entries=count,footer_bytes=len(footer),
          status=[206,206],sha256=digest(path)))


def directory(data,start):
    # ZIP64 uses absolute offsets. Expose only directory bytes at their actual positions.
    class Directory(io.BytesIO):
        def tell(self):
            return super().tell()+start

        def seek(self,offset,whence=0):
            p=(0,self.tell(),start+len(data))[whence]+offset
            require(start<=p<=start+len(data))
            return super().seek(p-start)+start

    return zipfile.ZipFile(Directory(data))


def members(data,start,name,count):
    found={}
    extras=[]
    with directory(data,start) as z:
        require(len(z.infolist())==count)
        for member in z.infolist():
            path=member.filename
            require(not PurePosixPath(path).is_absolute() and '..' not in PurePosixPath(path).parts)
            require(0<=member.header_offset<start)
            if not path.endswith('.mp3'):
                extras.append(path)
                continue
            m=re.fullmatch('fma_'+name+r'/(\d{3})/(\d{6})\.mp3',path)
            require(m and m[1]==m[2][:3] and not member.flag_bits&1)
            k=int(m[2])
            require(k not in found and member.file_size>0 and member.compress_size>0)
            found[k]=(member.file_size,member.CRC)
    return found,extras


def catalog():
    check()
    require(digest(ARCHIVE)==read(RECORD)['sha256'])
    csv.field_size_limit(3_000_000)
    labels,scope={},{}
    with zipfile.ZipFile(ARCHIVE) as archive:
        with io.TextIOWrapper(archive.open('fma_metadata/raw_tracks.csv'),encoding='utf-8') as f:
            for row in csv.DictReader(f):
                label=row['license_url'].strip().replace('http://','https://')
                if label in URLS and row['artist_id'] and row['track_id']:
                    k=int(row['track_id'])
                    require(k not in labels)
                    labels[k]=(int(row['artist_id']),label)
        with io.TextIOWrapper(archive.open('fma_metadata/tracks.csv'),encoding='utf-8') as f:
            rows=csv.reader(f)
            fields=list(zip(next(rows),next(rows)))
            require(next(rows)[0]=='track_id')
            col=fields.index(('set','subset'))
            for row in rows:
                k=int(row[0])
                require(k not in scope and row[col] in SIZES)
                scope[k]=row[col]
    return scope,labels


def verify(fetch_new=False):
    prior=read(SOURCE)
    require(prior['base_url']==URL)
    scope,labels=catalog()
    details={}
    previous={}
    for rank,name in enumerate(SIZES):
        entry=prior['head_only'][rank]
        require(entry['name']=='fma_'+name+'.zip')
        if fetch_new and not (CACHE/(name+'.json')).exists():
            fetch(name,entry)
        proof=read(CACHE/(name+'.json'))
        data=(CACHE/(name+'.dir')).read_bytes()
        require(proof['sha256']==hashlib.sha256(data).hexdigest())
        require(proof['etag']==entry['etag'] and proof['length']==int(entry['length']))
        count,size,offset=bounds(data[-98:],proof['length'])
        require((count,size,offset)==(proof['entries'],proof['directory_bytes'],proof['directory_offset']))
        require(len(data)==size+98)
        # A later read can reproduce every byte but not the original observation time.
        if OUT.is_file():
            original=read(OUT)['subsets'][name]['proof']
            require(set(proof)==set(original) and all(proof[k]==v for k,v in original.items() if k!='at'))
            proof=original
        found,extras=members(data,offset,name,count)
        require(set(extras)=={'fma_'+name+'/README.txt','fma_'+name+'/checksums'} and len(extras)==2)
        planned={k for k,v in scope.items() if SIZES.index(v)<=rank}
        covered=planned&labels.keys()&found.keys()
        keys=[found[k] for k in covered]
        common=previous.keys()&found.keys()
        details[name]=dict(proof=proof,mp3_names=len(found),other_names=sorted(extras),
            missing_catalog_ids=len(planned-found.keys()),unexpected_ids=len(found.keys()-planned),
            licensed_labels_in_both=len(covered),artist_ids_in_both=len({labels[k][0] for k in covered}),
            repeated_size_crc_entries=len(keys)-len(set(keys)),overlap_smaller=len(common),
            different_size_or_crc=sum(found[k]!=previous[k] for k in common))
        previous=found
        print(name,details[name],flush=True)
    return dict(catalog_and_headers=digest(SOURCE),base_url=URL,subsets=details,
        scope='Only ZIP64 central directories and end records. No local file header or audio payload. '
              'CRC and size are metadata, not content authentication or rights verification. No cohort selected.')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--fetch-metadata',action='store_true')
    args=parser.parse_args()
    obj=verify(args.fetch_metadata)
    if args.fetch_metadata and not OUT.exists():
        save(OUT,obj)
    require(obj==read(OUT))
    print('Verified',digest(OUT))
