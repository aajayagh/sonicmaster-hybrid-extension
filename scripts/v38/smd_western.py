"""Catalog-only comparison. Never follow a media link or choose an audio cohort."""
import argparse
from collections import Counter
from html import unescape
import re

from . import smd_chronology as years, smd_repertoire as rep
from .audit import require
from .catalog_recheck import SOURCE
from .common import D, check, digest, read, save

PAGE = 'r3cc-smd-western.html'
ORIGINAL = '85aa0fb812bcb393c48f4ab9aa33d8cd1c558776'
SHA = 'e8b18bb638b25f7c561ea76dc173837d4b2a62bf00a69d792ee77e8edab6f3ca'
BASE = 'https://www.audiolabs-erlangen.de/content/resources/MIR/SMD/01_western-music/data/'
REPORT = D/'smd_western.json'


def parse(markup):
    """Strictly validate the single four-column snapshot. A literal mp3 is not a link."""
    require(markup.count('<tbody>')==markup.count('</tbody>')==1, 'table count')
    body = markup.split('<tbody>',1)[1].split('</tbody>',1)[0]
    part = re.compile(r'\s*<tr>\s*<td>([0-9]+)</td>\s*<td>([^<]+)</td>\s*'
                      r'<td>([^<]+)</td>\s*<td>([^\n]+?)</td>\s*</tr>')
    rows = {}
    offset = 0
    while body[offset:].strip():
        entry = part.match(body,offset)
        require(entry is not None, 'unparsed row')
        pos,name,ensemble,cell = entry.groups()
        require(pos==str(len(rows)+1) and name not in rows and
                re.fullmatch(r'[a-zA-Z0-9_-]+',name) and ensemble.strip(), 'row identity')
        require(cell in ('mp3','<a download href="'+BASE+name+'.mp3">mp3</a>'), 'wrong file link')
        rows[name] = (unescape(ensemble.strip()),cell!='mp3')
        offset = entry.end()
    require(rows and len(rows)==body.count('<tr>')==body.count('</tr>'), 'incomplete catalog')
    rep.smd.group_counts(rows)
    return rows


def links(left,right):
    """Count name pairs and both distinct margins. A naming match has no acoustic meaning."""
    fields = [dict((n,n.split('_')) for n in seq) for seq in (left,right)]
    def counts(key):
        a,b = [Counter(key(row) for row in side.values()) for side in fields]
        shared = set(a)&set(b)
        return dict(groups=len(shared),pairs=sum(a[k]*b[k] for k in shared),
                    western=sum(a[k] for k in shared),piano=sum(b[k] for k in shared))
    return dict(all_pairs=len(left)*len(right),filename=counts(tuple),
                composer_work=counts(lambda r:tuple(r[:2])),performer_code=counts(lambda r:r[2]),
                date=counts(lambda r:r[3]))


def describe(rows, piano, history):
    counts = rep.smd.group_counts(rows)
    distinct = {k:len(v) for k,v in counts.items()}
    require(all(sum(v)==len(rows) for v in counts.values()), 'coverage')
    years_audit = years.compare(rows,history)
    instruments = Counter(v for v,_ in rows.values())
    hits = sum(bool(rep.terms(k.split('_')[1])) for k in rows)
    return dict(rows=len(rows),linked=sum(a for v,a in rows.values()),distinct=distinct,
                largest={k:max(v) for k,v in counts.items()},
                instrumentation=dict(sorted(instruments.items())),marker_coverage=hits,
                piano_comparison=links(rows,piano),maestro_comparison=years_audit)


def inspect():
    check()
    history_sha = rep.bound(years.REPORT,ORIGINAL)
    require(years.inspect()==read(years.REPORT), 'earlier comparison changed')
    require(digest(SOURCE/PAGE)==SHA,'different snapshot')
    html = (SOURCE/PAGE).read_text()
    require('creativecommons.org/licenses/by-nc-sa/3.0/' in html,'unidentified license link')
    rows = parse(html)
    require(len(rows)==200,'page coverage')
    piano = rep.smd.catalog_keys((SOURCE/'smd-piano-site.html').read_text())
    history = read(rep.PRIOR)['rows']
    views = {'all':rows,'linked':{k:v for k,v in rows.items() if v[1]},
             'plain_text':{k:v for k,v in rows.items() if not v[1]}}
    data = {k:describe(v,piano,history) for k,v in views.items()}
    for key in ('same_year_and_composer','prior_work_rule','either','both'):
        def num(tag):
            return data[tag]['maestro_comparison'][key]['pairs']
        require(num('all')==num('linked')+num('plain_text'), 'pair partition')
    require(sum((Counter(data[t]['instrumentation']) for t in ('linked','plain_text')),Counter())
            ==Counter(data['all']['instrumentation']), 'instrument partition')
    return dict(page=PAGE,page_sha256=SHA,history_sha256=history_sha,history_revision=ORIGINAL,
                panels=data,scope='Names, labels and link markup only. The smd_names field in the '
                'MAESTRO comparisons counts Western names. No claim about performers or recording identity.',
                audio_accessed=False,performance_scored=False,rights_cleared=False,cohort_selected=False)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    opt=parser.parse_args()
    result=inspect()
    if not opt.check and not REPORT.exists():
        save(REPORT,result)
    require(read(REPORT)==result,'catalog report changed')
    print(digest(REPORT),result['panels']['all']['distinct'])
