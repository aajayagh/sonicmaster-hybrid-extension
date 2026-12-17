"""Check concert grouping, conflicting references and rights labels without opening any music."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import io
import json
import re
from urllib.parse import urlsplit
import uuid
import zipfile

from . import catalog_recheck as cache
from .audit import require
from .common import check, digest, D, read, save
from .ensemble_catalog import identity

REPORT=D/'concert_catalog.json'
COMMIT='bd103295689ad11a5ed19038b7469e91b5c3c124'
PREFIX='arab-andalusian_metadata_v2/andalusian_'
LOOKUP=('form','mizan','nawba','tab')


def index(rows,key):
    d={r[key]:r for r in rows}
    require(len(d)==len(rows) and all(str(uuid.UUID(k))==k for k in d),'invalid or repeated identifier')
    return d


def archive_key(url):
    if url.startswith('archive.org/'):
        url='https://'+url
    u=urlsplit(url)
    match=re.fullmatch(r'/details/([a-zA-Z0-9._-]+)',u.path)
    require(u.scheme in ('http','https') and u.netloc=='archive.org' and match and not u.query
            and not u.fragment and match[1] not in ('.','..'),'ambiguous item')
    return match[1]


def seconds(stamp):
    require(re.fullmatch(r'\d\d:[0-5]\d:[0-5]\d',stamp),'timestamp')
    h,m,s=map(int,stamp.split(':'))
    return 3600*h+60*m+s


def times(sections):
    pairs=[(seconds(row['start_time']),seconds(row['end_time'])) for row in sections]
    require(pairs and all(x<y for x,y in pairs),'nonpositive section')
    ordered=sorted(pairs)
    peak=ordered[0][1]
    overlaps=[]
    for start,end in ordered[1:]:
        if start<peak:
            overlaps.append(min(peak,end)-start)
        peak=max(peak,end)
    return dict(sections=len(pairs),unsorted=ordered!=pairs,last_not_max=pairs[-1][1]!=peak,
                overlaps=overlaps,latest_end_s=peak)


def andalus(raw,source):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        wanted={PREFIX+k+'.json' for k in ('description','recording',*LOOKUP)}
        require(len(z.namelist())==len(set(z.namelist())) and
                {v.filename for v in z.infolist() if not v.is_dir() and not v.filename.startswith('__MACOSX/')}
                ==wanted and max(v.file_size for v in z.infolist())<800000,'metadata roster')
        def page(key):
            data=json.loads(z.read(PREFIX+key+'.json'))
            require(data['next'] is None and data['previous'] is None and
                    data['count']==len(data['results']),'incomplete page')
            return index(data['results'],'mbid' if key=='recording' else 'uuid')
        roster=page('recording')
        entries=index(json.loads(z.read(PREFIX+'description.json')),'mbid')
        definitions={k:page(k) for k in LOOKUP}
    require(roster.keys()==entries.keys() and len(roster)==164,'recording join')
    schedules={}
    addresses=defaultdict(list)
    for key,row in entries.items():
        require(all(row[k]==val for k,val in roster[key].items()),'recording title or ID')
        require(len({bool(row[k]) for k in ('sections','transliterated_title','musescore_url','archive_url')})==1,
                'inconsistent missing metadata')
        if not row['sections']:
            continue
        for section in row['sections']:
            require(all(definitions[k].get(section[k]['uuid'])==section[k] for k in LOOKUP),
                    'unknown section reference')
        schedules[key]=times(row['sections'])
        addresses[archive_key(row['archive_url'])].append(key)
    duplicates={k:v for k,v in addresses.items() if len(v)>1}
    item=source['metadata']['identifier']
    require(list(duplicates)==[item] and len(duplicates[item])==2,'cross-reference drift')
    original,=[x for x in source['files'] if x['name'].endswith('.mp3')]
    derivative,=[x for x in source['files'] if x['name'].endswith('.ogg')]
    require(original['source']=='original' and derivative['source']=='derivative'
            and derivative['original']==original['name'],'archive parent')
    return dict(mbids=len(entries),unique_titles=len({r['title'] for r in entries.values()}),
                unlinked=len(entries)-len(schedules),linked=len(schedules),
                distinct_raw=len({r['archive_url'] for r in entries.values() if r['archive_url']}),
                scheme_counts=dict(Counter(urlsplit(r['archive_url']).scheme or 'missing'
                                    for r in entries.values() if r['archive_url'])),
                archive_items=len(addresses),sections=sum(d['sections'] for d in schedules.values()),
                out_of_order=sum(d['unsorted'] for d in schedules.values()),
                last_not_max=sum(d['last_not_max'] for d in schedules.values()),
                sorted_overlaps_s={k:d['overlaps'] for k,d in schedules.items() if d['overlaps']},
                repeated_item=item,linked_mbids={k:schedules[k] for k in sorted(duplicates[item])},
                original_mp3_seconds=original['length'],ogg_derivative=True,
                licenseurl_field=bool(source['metadata'].get('licenseurl')))


def blob(raw):
    return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()


def saraga(tree):
    entries={v['path']:v for v in tree}
    require(len(entries)==len(tree) and
            {path.split('/')[0] for path in entries}=={'carnatic','hindustani'},'tree coverage')
    songs=defaultdict(set)
    mixes=defaultdict(set)
    envelopes=defaultdict(set)
    sessions=defaultdict(set)
    distinct=set()
    for path,row in entries.items():
        parts=path.split('/')
        tag=parts[0]
        if row['type']=='tree':
            require(1<=len(parts)<=3,'depth')
            if len(parts)==2:
                require(parts[1].count(' by ')==1,'session name')
                sessions[tag].add(path)
            if len(parts)==3:
                songs[tag].add(path)
                require(path+'/'+parts[2]+'.json' in entries,'missing catalog entry')
            continue
        require(row['type']=='blob' and path.endswith(('.csv','.md5','.json','.txt')),'metadata only')
        if len(parts)==2:
            require(path.endswith('.csv'),'unexpected index')
            continue
        require(len(parts)==4,'depth')
        base=path.rsplit('/',1)[0]
        if path.endswith('.mp3.md5'):
            require(row['size']==32 and parts[3]==parts[2]+'.mp3.md5','hash record')
            mixes[tag].add(base)
            distinct.add(row['sha'])
        if '.multitrack-' in parts[3] and parts[3].endswith('.md5'):
            envelopes[tag].add(base)
    result={}
    for tag in sorted(songs):
        require({p.rsplit('/',1)[0] for p in songs[tag]}==sessions[tag] and
                mixes[tag]<=songs[tag] and envelopes[tag]<=songs[tag],'parent directory')
        counts=Counter(p.rsplit('/',1)[0] for p in songs[tag])
        result[tag]=dict(song_folders=len(songs[tag]),session_folders=len(sessions[tag]),
                         distinct_suffixes=len({p.split(' by ')[1] for p in sessions[tag]}),
                         most_songs_one_folder=max(counts.values()),mix_md5_files=len(mixes[tag]),
                         missing_mix_md5=len(songs[tag]-mixes[tag]),multitrack_md5_folders=len(envelopes[tag]))
    return dict(branches=result,distinct_mix_checksum_blobs=len(distinct))

def tree_proof(root,nodes):
    """Bind every nested path to the published Git tree, including the mode of each file."""
    children=defaultdict(list)
    trees={'':root}
    for node in nodes:
        path=node['path']
        parent,_,name=path.rpartition('/')
        require(node['mode'] in ('040000','100644','100755') and
                (node['mode']=='040000')==(node['type']=='tree') and
                name not in ('','.','..') and not path.startswith('/'),'git entry')
        if node['type']=='tree':
            trees[path]=node['sha']
        key=name.encode()+ (b'/' if node['type']=='tree' else b'')
        raw=node['mode'].lstrip('0').encode()+b' '+name.encode()+b'\0'+bytes.fromhex(node['sha'])
        children[parent].append((key,raw))
    require(set(trees)==set(children),'tree hierarchy')
    for name,entries in children.items():
        data=b''.join(b for _,b in sorted(entries))
        marker=b'tree '+str(len(data)).encode()+b'\0'
        require(hashlib.sha1(marker+data).hexdigest()==trees[name],'tree SHA')


def inspect():
    check()
    cache.validate_sources()
    with (D/'source_checks.csv').open(newline='') as f:
        sources={x['id']:x for x in csv.DictReader(f)}
    pins={}
    def take(name,expected=None):
        k='concert22-'+name
        row=sources[k]
        require(not expected or row['url']==expected,'wrong metadata source')
        pins[k]=row['sha256']
        return cache.SOURCE/k
    zen=read(take('index.json','https://zenodo.org/api/records/1299215'))
    deposit=read(take('doi.json','https://api.datacite.org/dois/10.5281/zenodo.1299215'))['data']['attributes']
    edition=identity(zen,deposit,1299215,1299214,'by')
    item,=zen['files']
    require(item['key']=='arab-andalusian_metadata_v2.zip','metadata release')
    raw=take('164.zip',item['links']['self']).read_bytes()
    require(len(raw)==item['size']==51402 and 'md5:'+hashlib.md5(raw).hexdigest()==item['checksum'],
            'metadata integrity')
    aid='BrihiOrchestra_RTM1960s_QuddamRasdDayl'
    source=read(take('brihi.json','https://archive.org/metadata/'+aid))
    require(source['metadata']['identifier']==aid,'wrong archive')
    links=andalus(raw,source)
    base='https://api.github.com/repos/MTG/saraga'
    repo=read(take('saraga.json',base))
    head=read(take('saraga-head.json',base+'/commits/'+repo['default_branch']))
    require(head['sha']==COMMIT,'wrong revision')
    pointer=head['commit']['tree']
    root=read(take('saraga-root.json',pointer['url']))
    rows={x['path']:x['sha'] for x in root['tree']}
    listing=read(take('saraga-contents.json',base+'/contents/'))
    require(pointer['sha']==root['sha'] and not root['truncated'] and
            rows=={x['name']:x['sha'] for x in listing},'repository root')
    tree=read(take('saraga-tree.json',base+'/git/trees/'+rows['dataset']+'?recursive=1'))
    require(not tree['truncated'] and tree['sha']==rows['dataset'],'incomplete tree')
    tree_proof(tree['sha'],tree['tree'])
    stats=saraga(tree['tree'])
    for k in ('README.md','LICENSE.md'):
        label=take('saraga-'+k.lower(),'https://raw.githubusercontent.com/MTG/saraga/'+COMMIT+'/'+k)
        require(blob(label.read_bytes())==rows[k],'git file')
    notice=(cache.SOURCE/'concert22-saraga-license.md').read_text()
    require('audio recordings' in notice and 'CC BY-NC 4.0' in notice
            and 'by-nc/4.0/' in notice,'audio label')
    prior=read(D/'ensemble_catalog.json')
    require(prior['release_checks']['saraga']['label']=='cc-by-nc-sa-4.0'
            and prior['release_checks']['andalus']['label']=='cc-by-nc-4.0','edition labels')
    return dict(source_sha256=pins,prior_sha256=digest(D/'ensemble_catalog.json'),metadata_release=edition,
                andalus=links,saraga=dict(stats,commit=COMMIT,tree=tree['sha'],git_audio_label='cc-by-nc-4.0',
                     zenodo_label=prior['release_checks']['saraga']['label']),
                audio_opened=False,rights_cleared=False,stereo_verified=False,cohort_selected=False,
                scope='Shared identifiers, timestamps, credits and license labels are checks on metadata. '
                      'Checksums are counted by Git blob ID. No claims of performance independence or audio identity.')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    data=inspect()
    if not parser.parse_args().check:
        require(not REPORT.exists(),'already recorded')
        save(REPORT,data)
    require(data==read(REPORT),'concert record changed')
    print(digest(REPORT),data['andalus']['archive_items'],data['saraga']['distinct_mix_checksum_blobs'])
