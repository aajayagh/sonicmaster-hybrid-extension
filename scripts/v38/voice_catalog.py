"""Metadata checks for the two MULTIVOX deposits and LM-SSD, with no archive member reads."""
import argparse
import csv
import hashlib
import io
import re
import zipfile
from collections import Counter, defaultdict
from datetime import datetime
from decimal import Decimal
from pathlib import PurePosixPath

from . import catalog_recheck as old, musdb_history as ext
from .album_catalog import identity, normalized
from .audit import require
from .common import D, check, digest, read, save

CACHE = old.SOURCE.parent/'screening/voice-17'
REPORT = D/'voice_catalog.json'
DEPOSITS = {'multivox': (17058101,17058100,None), 'multivox2': (17065497,17065496,None),
            'lmssd': (20287765,20287764,'1.0')}
INDEX = {
    'C1': '945bac0fa3a5eb2e6b3b8520dd3d7af683a1f18422b9b9d9792caa51ef98bef9',
    'C2': '390ff3dc75734199f3de5ab280ab37d07d48467a724da51985e64fd157be0508',
    'C3': 'f60d512cf984ed76f25b37785e4f306ce39d1ec755656bd433ca2d99857c5d04',
    'C4': 'de8b1bffe6ffd83b73d7584d9368ab97f9f9db4eeb7bd30fe655c8faa2fa51fa',
    'lm-ssd_v1': '020b2931a7c637b9254c8e0f1feed887599de781350d0a930449373f5d0b278e',
}


class DirectoryOnly(io.BytesIO):
    """Resolve absolute archive offsets while refusing reads of any member bytes."""
    def __init__(self, data, offset):
        super().__init__(data)
        self.offset=offset
    def seek(self, pos, whence=0):
        if whence==0:
            if pos<self.offset:
                raise ValueError('outside directory')
            pos-=self.offset
        return super().seek(pos,whence)+self.offset
    def tell(self):
        return super().tell()+self.offset


def directory(raw, info):
    start, total = info['start'], info['size']
    require(start+len(raw)==total and len(raw)==info['directory_bytes']+98 and
            hashlib.sha256(raw).hexdigest()==info['sha256'], 'directory binding')
    # These ZIP64 archives have a 56-byte extended end, 20-byte locator and 22-byte end.
    right = total
    for size, packet in zip((22,20,56,info['directory_bytes']),info['requests'],strict=True):
        left = right-size
        require(packet['status']==206 and packet['range']==f'bytes {left}-{right-1}/{total}' and
                hashlib.sha256(raw[left-start:right-start]).hexdigest()==packet['sha256'], 'range')
        right = left
    require(right==start and raw[:4]==b'PK\x01\x02', 'archive offset')
    with zipfile.ZipFile(DirectoryOnly(raw,start)) as f:
        rows = f.infolist()
        require(f.start_dir==start and len(rows)==info['entries']==len({a.filename for a in rows})
                ==len({a.header_offset for a in rows}), 'directory roster')
    for item in rows:
        path = PurePosixPath(item.filename)
        require(not path.is_absolute() and '..' not in path.parts and item.flag_bits==0 and
                0<=item.header_offset<item.header_offset+30+item.compress_size<=start and
                (item.is_dir() or item.file_size>0), 'member metadata')
    return rows


def choir(rows, entries):
    paths = {r['Path']:r for r in rows}
    require(len(rows)==len(paths) and set(paths)=={a.filename.split('/')[1] for a in entries
            if a.is_dir() and a.filename.count('/')==2}, 'one directory per performance')
    stereo = defaultdict(dict)
    for a in entries:
        if 'ortf' not in a.filename.casefold():
            continue
        condition, key, name = a.filename.split('/')
        side = re.fullmatch(r'audio_ORTF_([LR])(2?)_Song(\d+)_(.+)\.wav',name)
        require(side and key in paths and condition==paths[key]['Condition'], 'ORTF location')
        channel, suffix, number, song = side.groups()
        parts = key.split('_')
        require(parts[2]=='S'+number and '_'.join(parts[3:-2])==song and
                channel not in stereo[key], 'ambiguous channel')
        stereo[key][channel] = (suffix,a.file_size,a.CRC)
    slots = Counter()
    sessions, second, partial = set(), Counter(), 0
    for key,r in paths.items():
        date = datetime.strptime(r['Date '].strip(),'%d/%m/%Y')
        condition, session = r['Condition'], (date,r['Session_ID'])
        tokens = key.split('_')
        require(tokens[:2]==[condition,date.strftime('%d%m%Y')] and
                condition in ('C1','C2','C3','C4'), 'condition or date')
        text = r['Song'].replace(' ','_')
        title = '_'.join(tokens[3:-2])
        require(title==text or title==text+'_PART1', 'title or part drift')
        partial += title!=text
        require(set(stereo[key])=={'L','R'}, 'unpaired channels')
        left, right = stereo[key]['L'], stereo[key]['R']
        require(left[:2]==right[:2] and left[2]!=right[2], 'unresolved stereo metadata')
        if left[0]:
            second[condition]+=1
        slots[session,tokens[2],condition]+=1
        sessions.add(session)
    long_rows = [r for r in rows if Decimal(r['Duration'])>=30]
    return dict(rows=len(rows), date_sessions=len(sessions), condition_counts=dict(Counter(
                r['Condition'] for r in rows)), orphan_channels=0, pairs=len(stereo),
                second_suffix_pairs=dict(second), part_suffix=partial, distinct_slots=len(slots),
                repeated_slots=sum(n>1 for n in slots.values()), literal_song_labels=len({r['Song'] for r in rows}),
                length_label_at_least_30_rows=len(long_rows),
                length_label_at_least_30_titles=len({r['Song'] for r in long_rows}),
                distinct_size_crc=len({item[1:] for pair in stereo.values() for item in pair.values()}))


def singer(entries):
    takes, mix, pickup = defaultdict(list), defaultdict(set), defaultdict(list)
    for a in entries:
        if not a.filename.endswith('.wav'):
            continue
        m = re.fullmatch(r'LM-SSD/audio/SSD(\d{3})_([A-Z]{2})_(CM|LM|GP|GL|GR|MixA|MixB)_'
                         r'(C[01])_([1-4][MF](?:_[1-4][MF])?)_(T[1-6])\.wav',a.filename)
        require(m, 'unrecognized take')
        uid, song, channel, condition, voice, take = m.groups()
        key = (uid,song,condition,voice,take)
        takes[uid].append((song,condition,take,channel))
        if channel in ('MixA','MixB','GL','GR'):
            require(condition=='C1' and channel not in mix[key], 'repeated track')
            mix[key].add(channel)
        if channel=='GP':
            pickup[a.file_size,a.CRC].append(key)
    for uid,items in takes.items():
        require(len({row[:3] for row in items})==1, 'inconsistent take')
        counts = Counter(row[3] for row in items)
        require(counts['GP']==1 and counts['LM']==counts['CM']>0, 'missing channel')
        require((items[0][1]=='C1')==(counts['MixA']==1), 'mix availability')
    require(all(v=={'MixA','MixB','GL','GR'} for v in mix.values()) and
            len(mix)==len({k[0] for k in mix}), 'mix pairing')
    require(all(len({k[1] for k in group})==1 for group in pickup.values()), 'pickup across titles')
    titles = Counter(k[1] for k in mix)
    return dict(wav_entries=sum(map(len,takes.values())), take_ids=len(takes),
                paired_mixes=len(mix), paired_mix_song_codes=len(titles),
                pairs_per_song=dict(Counter(map(str,titles.values()))),
                pickup_keys=len(pickup), pickup_key_sizes=dict(Counter(str(len(v)) for v in pickup.values())),
                pickup_keys_spanning_conditions=sum(len({k[2] for k in v})>1 for v in pickup.values()))


def inspect():
    check()
    old.validate_sources()
    with (D/'source_checks.csv').open(newline='') as stream:
        registry = {r['id']:r for r in csv.DictReader(stream)}
    inputs, records, members = {}, {}, {}
    for group,(release,parent,version) in DEPOSITS.items():
        a,b = f'r3-{group}-17.json',f'r3-{group}-dc-17.json'
        url = 'https://zenodo.org/api/records/'+str(release)
        require(registry[a]['url']==url and registry[b]['url']=='https://api.datacite.org/dois/'
                '10.5281/zenodo.'+str(release), 'catalog URL')
        z, dc = read(old.SOURCE/a), read(old.SOURCE/b)['data']['attributes']
        # Both MULTIVOX parts lack an explicit version field. Retain null and bind the record DOI.
        z['metadata'].setdefault('version',None)
        dc.setdefault('version',None)
        records[group] = identity(z,dc,release,parent,version)
        inputs.update({k:registry[k]['sha256'] for k in (a,b)})
        for item in z['files']:
            key = item['key']
            if key in ('README.md','metadata.csv'):
                capture = 'r3-multivox-17-'+key
                raw = (old.SOURCE/capture).read_bytes()
                require(group=='multivox' and registry[capture]['url']==item['links']['self']
                        and len(raw)==item['size'] and 'md5:'+hashlib.md5(raw).hexdigest()==item['checksum'],
                        'metadata member')
                inputs[capture]=registry[capture]['sha256']
            if not key.endswith('.zip'):
                continue
            name = key[:-4]
            p = CACHE/(key+'.json')
            require(name not in members and digest(p)==INDEX[name], 'directory receipt')
            mark = read(p)
            require(mark['catalog']==inputs[a] and mark['url']==item['links']['self'] and
                    mark['size']==item['size'], 'wrong archive')
            members[name] = directory((CACHE/(key+'.dir')).read_bytes(),mark)
    require(set(members)==set(INDEX) and len(inputs)==8, 'missing deposit')
    with (old.SOURCE/'r3-multivox-17-metadata.csv').open(encoding='utf-8-sig',newline='') as f:
        rows = list(csv.DictReader(f,strict=True))
    names = {normalized(r['Song']) for r in rows}
    titles, train, val = old.base.roster()
    require(ext.inspect()==read(D/'musdb_history.json'), 'prior history')
    outside = [v[0] for v in ext.fields(ext.INPUTS,('track',))]
    require(len(outside)==40 and all(t.count(' - ')==1 for t in outside), 'EXT labels')
    past = dict(train=[titles[t] for t in train], validation=[titles[t] for t in val],
                measured_medley_ext=[t.split(' - ')[1] for t in outside])
    return dict(deposits=records, source_sha256=inputs, index_receipts=INDEX,
                multivox=choir(rows,[a for n in INDEX if n.startswith('C') for a in members[n]]),
                lmssd=singer(members['lm-ssd_v1']),
                multivox_title_flags={k:dict(history=len(v),hits=sum(normalized(t) in names for t in v))
                                      for k,v in past.items()},
                scope='Catalog metadata only. Code, title and size/CRC groups cannot establish recording identity.',
                audio_opened=False, rights_cleared=False, cohort_selected=False)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    args = parser.parse_args()
    report = inspect()
    if not args.check:
        require(not REPORT.exists(), 'existing catalog')
        save(REPORT,report)
    require(read(REPORT)==report,'changed catalog')
    print(digest(REPORT),report['multivox'],report['lmssd'])
