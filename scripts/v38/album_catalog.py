"""Offline replay of two catalog descriptions and one ZIP index. Never read any member."""
import argparse
import csv
import io
import re
import struct
import unicodedata
import zipfile
from collections import Counter

from . import catalog_recheck as old
from .audit import require
from .common import D, check, digest, read, save

CACHE = old.SOURCE.parent/'screening/albumdb-v1'
REPORT = D/'album_catalog.json'
INDEX = 'db35b2c39dda83893d20c02488c8894dada93fc60db4c559158a2a59786bc7fe'
CAPTURE = 'd03d2f68dd08e7b3b04ba409025229874734662c0dbccc52b367426fe8756c21'
RELEASES = {'albumdb':(19683001,19683000,'1.0'), 'chorale':(20849469,15081740,'1.1.0')}


def identity(z, c, release, concept, version):
    """Compare DOI deposits to their versioned Zenodo records, including order of credits."""
    doi = '10.5281/zenodo.'+str(release)
    parent = '10.5281/zenodo.'+str(concept)
    meta = z['metadata']
    require(z['id']==release and z['doi']==c['doi']==doi and z['conceptdoi']==parent and
            meta['version']==c['version']==version and c['types']['resourceTypeGeneral']=='Dataset'
            and [x['relatedIdentifier'] for x in c['relatedIdentifiers']
                 if x['relationType']=='IsVersionOf']==[parent], 'release identity')
    require([x['name'] for x in meta['creators']]==[x['name'] for x in c['creators']]
            and meta['title']==c['titles'][0]['title'], 'credit mismatch')
    require(meta['access_right']=='open' and meta['license']['id']=='cc-by-4.0'
            and [x['rightsIdentifier'] for x in c['rightsList']]==['cc-by-4.0']
            and c['rightsList'][0]['rightsUri']=='https://creativecommons.org/licenses/by/4.0/legalcode',
            'license label')
    return dict(doi=doi, parent=parent, version=version, date=meta['publication_date'],
                access=meta['access_right'], license_label=meta['license']['id'], files=len(z['files']))


def directory(raw, total):
    """Decode just the terminal directory. Flag 8 means file sizes follow the compressed data."""
    require(len(raw)>=22,'short directory')
    sig, disk, first, n, count, size, start, comment = struct.unpack('<4s4H2LH',raw[-22:])
    require(sig==b'PK\x05\x06' and disk==first==comment==0 and n==count==11
            and size+22==len(raw) and start+len(raw)==total,'directory bounds')
    records = []
    offset = 0
    for _ in range(count):
        require(offset+46<=size,'short header')
        h = struct.unpack_from('<4s6H3L5H2L',raw,offset)
        end = offset+46+sum(h[10:13])
        require(h[0]==b'PK\x01\x02' and h[13]==0 and end<=size and h[-1]+30+h[8]<=start,
                'bad record')
        name = raw[offset+46:offset+46+h[10]].decode('ascii')
        records.append((name,h[3],h[4],h[7],h[8],h[9],h[-1]))
        offset = end
    require(offset==size and len({r[-1] for r in records})==count,'duplicate offset or trailing bytes')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        require(records==[(x.filename,x.flag_bits,x.compress_type,x.CRC,x.compress_size,
                           x.file_size,x.header_offset+start) for x in z.infolist()],'ZIP reader')
    require(records[0]==('masters_stereo/',0,0,0,0,0,0),'parent folder')
    songs = {}
    for path, flags, codec, crc, packed, size, _ in records[1:]:
        m = re.fullmatch(r"masters_stereo/(\d\d) - ([A-Za-z '()]+)\.wav",path)
        require(m and flags==8 and codec==8 and packed>0 and size>0,'unexpected master')
        slot, title = m.groups()
        require(int(slot) not in songs and title.strip(),'duplicate or empty track')
        songs[int(slot)] = (title,crc,size)
    require(set(songs)==set(range(1,11)), 'album track numbers')
    return songs


def normalized(title):
    s = unicodedata.normalize('NFKD',old.base.key(title))
    return ''.join(c for c in s if c.isalnum())


def flags(names, split, titles, credits):
    keys = Counter(map(normalized,names))
    aliases = {normalized(n) for n in ('Tom McKenzie','Thomas McKenzie','McKenzie, Thomas')}
    require('' not in keys and split<=titles.keys() and split<=credits.keys(),'scope')
    counts = [keys[normalized(titles[k])] for k in split]
    return dict(sources=len(split), credited=sum(bool(credits[k]) for k in split),
                title_pairs=sum(counts), flagged_history=sum(x>0 for x in counts),
                artist_hits=sum(any(normalized(v['name']) in aliases for v in credits[k]) for k in split))


def inspect():
    check()
    old.validate_sources()
    with (D/'source_checks.csv').open(newline='') as f:
        registry = {r['id']:r for r in csv.DictReader(f)}
    inputs, docs, links = {}, {}, {}
    for key,(release,parent,version) in RELEASES.items():
        a,b = 'r3-'+key+'-17.json','r3-'+key+'-datacite-17.json'
        require(registry[a]['url']=='https://zenodo.org/api/records/'+str(release) and
                registry[b]['url']=='https://api.datacite.org/dois/10.5281/zenodo.'+str(release),
                'catalog URL')
        inputs.update({k:registry[k]['sha256'] for k in (a,b)})
        docs[key] = read(old.SOURCE/a)
        links[key] = identity(docs[key],read(old.SOURCE/b)['data']['attributes'],release,parent,version)
    album = docs['albumdb']
    require('Tom McKenzie' in album['metadata']['description'] and
            'ten different chorales' in docs['chorale']['metadata']['description'],'unit descriptions')
    archive, = [r for r in album['files'] if r['key']=='masters_stereo.zip']
    require(archive['checksum']=='md5:06ff09dfe1d03788c71071b419eb0366' and
            archive['size']==339528043,'published archive metadata')
    idx, record = CACHE/'directory.bin', CACHE/'capture.json'
    require(not idx.is_symlink() and not record.is_symlink() and digest(idx)==INDEX and
            digest(record)==CAPTURE,'capture hashes')
    capture = read(record)
    length = archive['size']
    require(capture['total']==length and capture['sha256']==INDEX and
            capture['url']==archive['links']['self'] and
            [(v['status'],v['range']) for v in capture['requests']]==[
                (206,f'bytes {length-22}-{length-1}/{length}'),
                (206,f'bytes {length-idx.stat().st_size}-{length-23}/{length}')], 'ranges')
    tracks = directory(idx.read_bytes(),length)
    names = [x[0] for x in tracks.values()]
    credits = old.recheck(return_credits=True)
    titles,train,val = old.base.roster()
    require(len(train)==420 and len(val)==80 and not train&val and train|val==credits.keys()==titles.keys(),
            'development inventory')
    comparison = {k:flags(names,s,titles,credits) for k,s in [('train',train),('val',val)]}
    return dict(inputs=inputs, releases=links, capture_sha256=CAPTURE, index_sha256=INDEX,
                index_bytes=idx.stat().st_size, archive_bytes=length, titles=len(names),
                distinct_titles=len(set(map(normalized,names))),
                distinct_crc_fields=len({x[1] for x in tracks.values()}),
                archive_checksum_verified=False, comparison=comparison,
                history_sha256=digest(old.TARGET), members_read=False, cohort_selected=False,
                signal_checked=False, rights_cleared=False)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    args = parser.parse_args()
    result = inspect()
    if not args.check:
        require(not REPORT.exists(),'existing receipt')
        save(REPORT,result)
    require(read(REPORT)==result,'report changed')
    print(digest(REPORT),result['comparison'],result['distinct_titles'],result['distinct_crc_fields'])
