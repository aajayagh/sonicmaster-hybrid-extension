"""Inventory source credits on the permitted clean split. No audio, outcomes or cohort selection."""
import csv
import hashlib
import html
import io
import json
import re
import subprocess
import sys
import unicodedata
from urllib.parse import urlparse, urljoin

from .common import D, LOCAL, PANEL, ROOT, digest, read, save
from scripts.v37.remote import check, now

CACHE=LOCAL.parent/'credits'
SOURCES=LOCAL.parent/'sources'
SPLIT=ROOT/'artifacts/10_extension/v5/clean_retrain/clean_splits.json'
MANIFEST=ROOT/'artifacts/v36/val/val_manifest.csv'
PREVIOUS='e90618ce042b75077e7824a6f38ec5670efabf46'
TRACKS='docs/v35/sonic_val/artist_credits.csv'


def key(value):
    return ' '.join(unicodedata.normalize('NFC',html.unescape(value)).casefold().split())


def roster():
    spec=read(ROOT/'artifacts/10_extension/v5/post_c3b/r11/protocol.json')
    assert digest(SPLIT)==spec['data']['split_sha']
    assert digest(MANIFEST)==read(SPLIT.parent/'clean_targets.json')['val_manifest_sha256']
    registered=read(SPLIT)
    train=set(map(str,registered['train_sources']))
    val=set(map(str,registered['val_sources']))
    assert (len(train),len(val),len(train&val))==(420,80,0)
    titles={}
    with MANIFEST.open() as f:
        for row in csv.DictReader(f):
            sid=row['source_id']
            assert row['split']=='val' and sid in train|val and sid.isdecimal()
            assert titles.setdefault(sid,row['name'])==row['name']
    assert set(titles)==train|val
    return titles,train,val


def load_previous(titles):
    raw=subprocess.check_output(['git','-C',str(PANEL),'show',PREVIOUS+':'+TRACKS])
    names={k:[] for k in titles}
    for row in csv.DictReader(io.StringIO(raw.decode())):
        sid=row['source_id']
        if sid not in titles or row['status']!='VERIFIED':
            continue
        assert key(row['release_title'])==key(titles[sid])==key(row['catalog_title'])
        assert row['credited_artist'] and row['evidence_url']
        names[sid].append(dict(method='prior',name=row['credited_artist'],artist=row['artist_id'],
                               link=row['evidence_url']))
    path=SOURCES/'mtg-raw-meta'
    with path.open() as f:
        for i,row in enumerate(csv.DictReader(f,delimiter='\t'),2):
            sid=str(int(row['TRACK_ID'].removeprefix('track_')))
            if sid in titles and key(row['TRACK_NAME'])==key(titles[sid]) and row['ARTIST_NAME']:
                aid=str(int(row['ARTIST_ID'].removeprefix('artist_')))
                names[sid].append(dict(method='MTG',name=row['ARTIST_NAME'],artist=aid,line=i))
    return names,hashlib.sha256(raw).hexdigest()


def valid(url,sid):
    parsed=urlparse(url)
    return parsed.scheme=='https' and parsed.hostname in ('jamendo.com','www.jamendo.com') and (
        re.fullmatch(r'/(?:[a-z]{2}/)?track/'+sid+r'(?:/[^/]*)?/?',parsed.path) is not None)


def fetch(session,sid,title):
    from bs4 import BeautifulSoup
    url='https://www.jamendo.com/track/'+sid
    for _ in range(4):
        check()
        if not valid(url,sid):
            return dict(status='bad-link')
        response=session.get(url,timeout=(6,18),allow_redirects=False)
        if response.is_redirect:
            url=urljoin(url,response.headers['Location'])
            continue
        if response.status_code!=200:
            return dict(status=str(response.status_code))
        view=BeautifulSoup(response.content,'html.parser')
        og=view.find('meta',property='og:title')
        canonical=view.find('meta',property='og:url')
        if not og or not canonical or not valid(canonical.get('content',''),sid):
            return dict(status='unverified')
        label=html.unescape(og['content']).strip()
        name=' '.join(label.removesuffix(' | Jamendo Music | Free music downloads').split())
        expected=' '.join(html.unescape(title).split())
        suffix=' - '+expected
        if not name.endswith(suffix) or not name[:-len(suffix)].strip():
            return dict(status='title mismatch')
        return dict(status='verified',method='track',name=name[:-len(suffix)].strip(),artist='',
                    link=canonical['content'],label=label,sha256=hashlib.sha256(response.content).hexdigest())
    return dict(status='redirect limit')


def catalog_summary(names,train,val):
    """Conservative metadata flags, not a decision that two recordings coincide."""
    def aliases(group):
        return {key(item['name']) for sid in group for item in names[sid] if item['name']}
    def ids(group):
        return {str(int(item['artist'])) for sid in group for item in names[sid]
                if str(item.get('artist','')).isdecimal() and int(item['artist'])>0}
    known=aliases(train)&aliases(val)
    same=ids(train)&ids(val)
    by_name={s for s in val if aliases([s])&known}
    by_id={s for s in val if ids([s])&same}
    return dict(shared_name_strings=len(known),shared_nonempty_artist_ids=len(same),
                train_sources_with_artist_id=sum(bool(ids([k])) for k in train),
                val_sources_with_artist_id=sum(bool(ids([k])) for k in val),
                validation_sources_sharing_name=len(by_name),validation_sources_sharing_artist_id=len(by_id),
                caution='Shared names flag possible common artists. ID coverage is incomplete. All recordings retained.')


def main(argv=None):
    check()
    args=sys.argv[1:] if argv is None else argv
    titles,train,val=roster()
    names,previous_hash=load_previous(titles)
    gaps=sorted([k for k,v in names.items() if not v],key=int)
    if args == ['--fetch-missing']:
        import requests
        sys.path.insert(0,str(SOURCES.parent/'tools'))
        with requests.Session() as client:
            client.headers.update({'User-Agent':'SC203 research metadata verification'})
            for sid in gaps:
                file=CACHE/'track'/(sid+'.json')
                if file.exists():
                    continue
                try:
                    entry=fetch(client,sid,titles[sid])
                except requests.RequestException as exc:
                    print('Transient transport error',type(exc).__name__,flush=True)
                    break
                if entry['status'] in ('429','403') or entry['status'].startswith('5'):
                    print('Stopped at server response',entry['status'],flush=True)
                    break
                save(file,dict(**entry,source_id=sid,time=now()))
    elif args==['--recheck-whitespace']:
        import requests
        sys.path.insert(0,str(SOURCES.parent/'tools'))
        with requests.Session() as client:
            client.headers.update({'User-Agent':'SC203 research metadata verification'})
            for sid in gaps:
                src=CACHE/'track'/(sid+'.json')
                dest=CACHE/'whitespace'/(sid+'.json')
                if src.exists() and read(src)['status']=='title mismatch' and not dest.exists():
                    row=fetch(client,sid,titles[sid])
                    assert row['status']=='verified'
                    save(dest,dict(**row,source_id=sid,time=now(),first=digest(src)))
    elif args not in ([],['--verify']):
        raise ValueError('Use --fetch-missing, --recheck-whitespace, --verify or no argument')
    statuses={}
    for sid in gaps:
        doc=CACHE/'track'/(sid+'.json')
        if not doc.exists():
            continue
        row=read(doc)
        resolved=CACHE/'whitespace'/(sid+'.json')
        if resolved.is_file():
            assert row['status']=='title mismatch' and read(resolved)['first']==digest(doc)
            row=read(resolved)
        assert sid==row['source_id']
        statuses[row['status']]=statuses.get(row['status'],0)+1
        if row['status']=='verified':
            assert valid(row['link'],sid)
            assert key(row['name']+' - '+titles[sid])==key(row['label'].removesuffix(
                ' | Jamendo Music | Free music downloads'))
            names[sid].append(row)
    def count(keys):
        return dict(roster=len(keys),identified=sum(bool(names[k]) for k in keys),
                    unresolved=sum(not names[k] for k in keys))
    result=dict(train=count(train),validation=count(val),prior_sha=previous_hash,split=digest(SPLIT),
                manifest=digest(MANIFEST),mtg=digest(SOURCES/'mtg-raw-meta'),initial_gaps=len(gaps),
                track_status=statuses,multiple_names=sum(len({key(i['name']) for i in names[k]})>1 for k in names),
                scope='Credits only. No audio, outside cohort selection, signal processing, or quality labels.')
    result['catalog_flags']=catalog_summary(names,train,val)
    manifest={k:[(i['method'],i.get('sha256'),i.get('line')) for i in row] for k,row in sorted(names.items())}
    result['artist_lookup_sha256']=hashlib.sha256(
        json.dumps(manifest,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    result['catalog_revision']=PREVIOUS
    if args==['--verify']:
        stored=read(D/'credit_audit.json')
        assert all(stored[k]==v for k,v in result.items())
        print('Verified catalog audit and split digests')
    else:
        print(json.dumps(result),flush=True)
    return names,result


if __name__=='__main__':
    main()
