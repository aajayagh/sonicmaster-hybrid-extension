"""Offline check of public release metadata. No media, cohort, or inferred licenses."""
import argparse
from collections import Counter
import csv
from hashlib import md5, sha256
import io
from itertools import combinations
import zipfile

from . import catalog_recheck as prior
from .album_catalog import normalized
from .audit import require
from .common import D, check, digest, read, save

REPORT=D/'ensemble_catalog.json'
RELEASES={
    'jazz':(24626406,22943962,'by-nc-sa'),
    'chorale':(21217248,21217247,'by'),
    'saraga':(4301737,1256126,'by-nc-sa'),
    'andalus':(1291776,1291775,'by-nc')
}
MEMBERS={'README.md','LICENSE','songs.csv','musicians.csv','debleed.json'}


def identity(source,deposit,number,concept,rights):
    z=source['metadata']
    doi='10.5281/zenodo.'+str(number)
    parent='10.5281/zenodo.'+str(concept)
    require(source['id']==number and source['doi']==doi==deposit['doi'] and
            source['conceptdoi']==parent and deposit['types']['resourceTypeGeneral']=='Dataset'
            and [x['relatedIdentifier'] for x in deposit['relatedIdentifiers']
                 if x['relationType']=='IsVersionOf']==[parent],'edition')
    a,b=z['title'],deposit['titles'][0]['title']
    require(a.casefold()==b.casefold() and z['access_right']=='open' and
            [x['name'] for x in z['creators']]==[x['name'] for x in deposit['creators']] and
            z['publication_date'][:4]==str(deposit['publicationYear']),'record fields')
    label='cc-'+rights+'-4.0'
    uri='https://creativecommons.org/licenses/'+rights+'/4.0'
    links=[item for item in deposit['rightsList'] if item.get('rightsUri','').startswith('https://')]
    require(z['license']['id']==label and len(links)==1 and
            links[0]['rightsUri'] in (uri,uri+'/legalcode') and
            links[0].get('rightsIdentifier',label)==label,'license label')
    return dict(doi=doi,concept=parent,zenodo_version=z.get('version'),datacite_version=deposit.get('version'),
                identical_title=a==b,date=z['publication_date'],label=label,uri=links[0]['rightsUri'],
                files=len(source['files']))


def roster(songs,players):
    ids={r['musician_id'] for r in players}
    require(len(ids)==len(players)>0 and all(k.isdecimal() for k in ids),'musician identifiers')
    slots=[r['song_id'] for r in songs]
    require(len(songs)>1 and len(set(slots))==len(slots) and
            all(x.isdecimal() for x in slots),'song identifiers')
    groups=[]
    protocols=Counter()
    notices=Counter()
    for row in songs:
        require(row['synchronous'] in ('True','False'),'unknown protocol')
        protocol='sync' if row['synchronous']=='True' else 'async'
        parts=row['playing.musician_ids'].split('-')
        require(len(parts)==len(set(parts)) and set(parts)<=ids,'player join')
        groups.append(set(parts))
        protocols[protocol]+=1
        text=row['copyright'].strip()
        require(text,'missing notice field')
        if text!='NA':
            notices[protocol]+=1
    pairs=Counter(len(x&y) for x,y in combinations(groups,2))
    require(sum(pairs.values())==len(songs)*(len(songs)-1)//2,'pair coverage')
    return dict(songs=len(slots),protocols=dict(protocols),players=len(ids),
                distinct_titles=len({normalized(x['title']) for x in songs}),
                subdirectories=len({x['song_subdir_basename'] for x in songs}),
                lineups=len(set(map(frozenset,groups))),used_players=len(set.union(*groups)),
                common_to_all=len(set.intersection(*groups)),pairs=sum(pairs.values()),
                shared_players_per_pair={str(k):v for k,v in sorted(pairs.items())},
                non_na_notices=dict(notices),unresolved_na=len(songs)-sum(notices.values()))


def catalog(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        require(len(z.infolist())==len(MEMBERS) and set(z.namelist())==MEMBERS and
                all(0<i.file_size<100000 and not i.flag_bits&1 for i in z.infolist()),'catalog members')
        payload={name:z.read(name) for name in sorted(MEMBERS)}
    def records(name):
        return list(csv.DictReader(io.StringIO(payload[name].decode('utf-8-sig'))))
    readme=payload['README.md'].decode()
    license_text=payload['LICENSE'].decode()
    require('10.5281/zenodo.24626406' in readme and 'same bar grid' in readme and
            'whole-band physical takes' in readme and 'original audio recordings' in license_text
            and 'https://creativecommons.org/licenses/by-nc-sa/4.0/legalcode' in license_text,
            'release description')
    return records('songs.csv'),records('musicians.csv'),{k:sha256(v).hexdigest() for k,v in payload.items()}


def inspect():
    check()
    prior.validate_sources()
    with (D/'source_checks.csv').open(newline='') as f:
        registry={x['id']:x for x in csv.DictReader(f)}
    inputs={}
    def source(key,url):
        row=registry[key]
        require(row['url']==url,'reference')
        inputs[key]=row['sha256']
        return prior.SOURCE/key
    releases={}
    for key,(number,concept,rights) in RELEASES.items():
        name='ensemble21-'+key
        path='https://zenodo.org/api/records/'+str(number)
        info=read(source(name+'.json',path))
        deposit=read(source(name+'-doi.json','https://api.datacite.org/dois/10.5281/zenodo.'+str(number)))
        releases[key]=identity(info,deposit['data']['attributes'],number,concept,rights)
        if key=='jazz':
            item,=[p for p in info['files'] if p['key']=='JazzSAMBA-catalog.zip']
            url=path+'/files/'+item['key']+'/content'
            require(item['links']['self']==url,'archive URL')
            raw=source(name+'-catalog.zip',url).read_bytes()
            require(len(raw)==item['size']==14362 and 'md5:'+md5(raw).hexdigest()==item['checksum'],
                    'archive catalog')
            songs,players,members=catalog(raw)
    source('cc-by-nc-sa','https://creativecommons.org/licenses/by-nc-sa/4.0/legalcode.en')
    data=roster(songs,players)
    require(data['songs']==76 and data['subdirectories']==76 and data['players']==8
            and data['protocols']=={'sync':26,'async':50},'release totals')
    names={normalized(x['title']) for x in songs}
    titles,train,val=prior.base.roster()
    overlaps={k:dict(ids=len(s),title_matches=sum(normalized(titles[x]) in names for x in s))
              for k,s in [('train',train),('validation',val)]}
    return dict(source_sha256=inputs,release_checks=releases,catalog_members_sha256=members,
                jazz=data,title_flags=overlaps,audio_opened=False,rights_cleared=False,
                stereo_verified=False,cohort_selected=False,
                scope='Catalog only. Same players can link different songs. Take folders are not independent '
                      'sources. Notices do not resolve composition rights. No split files or mixes inspected.')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    data=inspect()
    if not args.check:
        require(not REPORT.exists(),'already recorded')
        save(REPORT,data)
    require(read(REPORT)==data,'catalog changed')
    print(digest(REPORT),data['jazz'],data['title_flags'])
