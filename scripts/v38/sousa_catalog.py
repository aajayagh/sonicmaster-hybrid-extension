"""Count catalog entries and format aliases without fetching media or certifying rights."""
import argparse
from collections import Counter,defaultdict
import csv
from html import unescape
from html.parser import HTMLParser
import re
from urllib.parse import unquote

from . import catalog_recheck as old, musdb_history as ext
from .album_catalog import normalized
from .audit import require
from .common import D, check, digest, read, save

REPORT=D/'sousa_catalog.json'
SITE='https://commons.wikimedia.org'
SERIES='/wiki/Category:The_Complete_Marches_of_John_Philip_Sousa'
ENTRY=re.compile(r'class="gallerytext"><a href="([^"]+)"[^>]+title="File:([^"]+)">([^<]+)</a>\s*([^;]+);')


class Gallery(HTMLParser):
    def __init__(self):
        super().__init__()
        self.files=[]
        self.volumes=[]
        self.content=[]

    def handle_starttag(self,tag,attrs):
        if tag=='a':
            path=dict(attrs).get('href','') or ''
            if path.startswith('/wiki/File:'):
                self.files.append(path)
            if path.startswith(SERIES+':_Vol._'):
                self.volumes.append(path)

    def handle_data(self,s):
        if s.strip():
            self.content.append(s.strip())


def page(text):
    obj=Gallery()
    obj.feed(text)
    obj.close()
    return obj


def work(stem):
    titles=re.findall(r'"([^"]+)"',stem)
    if not titles:
        other=re.fullmatch(r'Sousa (.+) United States Marine Band',stem)
        require(other,'unrecognized alternative spelling')
        titles=[other[1]]
    require(len(titles)==1 and titles[0].strip(),'unrecognized title')
    return normalized(titles[0].replace('&',' and '))


def listing(text):
    files=list(dict.fromkeys(page(text).files))
    rows=ENTRY.findall(text)
    require(set(files)=={unescape(r[0]) for r in rows} and len(rows)==len(files),'missing or duplicated row')
    result={}
    for path,label,caption,field in rows:
        path=unescape(path)
        name=unescape(label)
        require(name==unescape(caption)==unquote(path[len('/wiki/File:'):]).replace('_',' '),'bad identity')
        stem,ext=name.rsplit('.',1)
        if ext=='png':
            require(stem.startswith('The Complete Marches of John Philip Sousa Vol. '),'unexpected image')
            continue
        match=re.fullmatch(r'(\d+) min (\d+) s',field)
        require(match and int(match[2])<60 and ext in ('mp3','ogg','oga'),'bad medium')
        result[path]=dict(base=stem,title=work(stem),format=ext,seconds=int(match[1])*60+int(match[2]))
    require(len(result)+1==len(files),'expected a single cover')
    return result


def counts(entries):
    stems=defaultdict(list)
    titles=defaultdict(list)
    for item in entries.values():
        stems[item['base']].append(item)
        titles[item['title']].append(item)
    paired=[r for r in stems.values() if len(r)>1]
    require(all(len(rows)==2 and {x['format'] for x in rows} in ({'mp3','ogg'},{'mp3','oga'})
                for rows in paired),'ambiguous extension pair')
    return dict(entries=len(entries),formats=dict(Counter(r['format'] for r in entries.values())),
                bases=len(stems),pairs=len(paired),paired_same_duration=sum(
                   r[0]['seconds']==r[1]['seconds'] for r in paired),
                title_keys=len(titles),multiplicity={str(k):v for k,v in Counter(map(len,titles.values())).items()},
                shortest_seconds=min(r['seconds'] for r in entries.values()),
                longest_seconds=max(r['seconds'] for r in entries.values()))


def inspect():
    check()
    old.validate_sources()
    with (D/'source_checks.csv').open(newline='') as stream:
        catalog={r['id']:r for r in csv.DictReader(stream)}
    pins={}
    def take(name):
        key='r3-sousa-band-'+name+'.html'
        record=catalog[key]
        pins[key]=record['sha256']
        url=record['url']
        require(url.startswith(SITE+'/wiki/'),'site')
        return url[len(SITE):],(old.SOURCE/key).read_text()
    url,text=take('marches')
    require(url==SERIES,'series')
    children=set(page(text).volumes)
    require(len(children)==6,'volume coverage')
    series,volumes,probes={},{},{}
    for i in range(1,7):
        path,body=take('v'+str(i))
        require(path in children and path.startswith(SERIES+':_Vol._'+str(i)+'_'),'wrong volume')
        titles=listing(body)
        require(series.keys().isdisjoint(titles),'repeated path')
        series.update(titles)
        volumes[str(i)]=counts(titles)
        if i not in (1,3,6):
            continue
        refs=[]
        for typ in ('mp3','ogg'):
            link,card=take('track-'+str(i)+'-'+typ)
            require(link==next(k for k,v in titles.items() if v['format']==typ),'sample by format')
            parsed=page(card)
            text=' '.join(' '.join(parsed.content).split())
            length=re.search(r'Original file \([^()]+length (\d+) min (\d+) s,',text)
            require(length and int(length[1])*60+int(length[2])==titles[link]['seconds'],'card duration')
            refs.append((link,parsed.files,text))
        a,b=refs
        same=titles[a[0]]['base']==titles[b[0]]['base']
        linked=a[0] in b[1] and b[0] in a[1] and all('Other versions' in v[2] for v in refs)
        probes[str(i)]=dict(equal_base=same,equal_seconds=titles[a[0]]['seconds']==titles[b[0]]['seconds'],
                            reciprocal_links=linked)
    keys={r['title'] for r in series.values()}
    titles,train,val=old.base.roster()
    require(ext.inspect()==read(D/'musdb_history.json'),'external manifest')
    outside=[v[0] for v in ext.fields(ext.INPUTS,('track',))]
    require(len(outside)==40 and all(t.count(' - ')==1 for t in outside),'EXT names')
    prior=dict(train=[titles[t] for t in train],validation=[titles[t] for t in val],
               medley_ext=[t.split(' - ')[1] for t in outside])
    return dict(source_sha256=pins,volumes=volumes,total=counts(series),spot_checks=probes,
                name_flags={k:dict(history=len(v),matches=sum(normalized(t.replace('&',' and ')) in keys
                            for t in v)) for k,v in prior.items()},
                scope='Metadata only. Rounded lengths, shared filenames and work titles cannot establish '
                      'identical audio or distinct recording sessions. Only six record pages examined.',
                audio_opened=False,rights_cleared=False,stereo_verified=False,cohort_selected=False)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    data=inspect()
    if not args.check:
        require(not REPORT.exists(),'already recorded')
        save(REPORT,data)
    require(read(REPORT)==data,'catalog changed')
    print(digest(REPORT),data['total'],data['spot_checks'],data['name_flags'])
