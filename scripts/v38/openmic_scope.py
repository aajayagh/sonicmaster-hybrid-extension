"""Verify OpenMIC naming and catalog intersections without parsing labels or recordings."""
import argparse
import csv
import hashlib
import re

from .common import D,LOCAL,digest,read,save
from .fma_directory import catalog,require
from scripts.v37.remote import check

OUT=D/'openmic_scope.json'
TREE='e0c25c616558f6acc3938a383ffcdb047e9be2af'
FILES={'openmic-split-a':'examples/split01_train.csv','openmic-split-b':'examples/split01_test.csv',
       'openmic-map':'class-map.json','openmic-pin-readme':'README.md','openmic-parse':'old_scripts/parse_aggregated_responses.py'}


def partition(text):
    lines=text.splitlines()
    require(bool(lines) and all(re.fullmatch('[0-9]{6}_[0-9]+',k) for k in lines))
    tracks={int(k[:6]) for k in lines}
    require(len(tracks)==len(lines))
    return tracks


def audit():
    check()
    base=LOCAL.parent/'sources'
    with (D/'source_checks.csv').open() as f:
        expected={r['id']:r for r in csv.DictReader(f)}
    tree=read(base/'openmic-tree')
    require(not tree['truncated'] and tree['sha']==TREE)
    blob={v['path']:v['sha'] for v in tree['tree'] if v['type']=='blob'}
    hashes={}
    for label in (*FILES,'openmic-tree','openmic-zen','openmic-paper'):
        p=base/label
        entry=expected[label]
        require(digest(p)==entry['sha256'] and p.stat().st_size==int(entry['bytes']))
        hashes[label]=entry['sha256']
        if label in FILES:
            require(entry['url']=='https://raw.githubusercontent.com/cosmir/openmic-2018/'+TREE+'/'+FILES[label])
            contents=p.read_bytes()
            head=b'blob '+str(len(contents)).encode()+b'\0'
            require(hashlib.sha1(head+contents).hexdigest()==blob[FILES[label]])
    left,right=(partition((base/label).read_text()) for label in ('openmic-split-a','openmic-split-b'))
    require(not left&right and (len(left),len(right))==(14915,5085))
    universe=left|right
    mapping=read(base/'openmic-map')
    require(len(mapping)==20 and mapping['voice']==19)
    info=read(base/'openmic-zen')
    require(info['metadata']['title']=='OpenMIC-2018' and '10 second snippets' in info['metadata']['description'])
    groups,labels=catalog()
    counts={}
    for name,seen in [('a',left),('b',right),('all',universe)]:
        in_archive=seen&groups.keys()
        tagged=in_archive&labels.keys()
        counts[name]=dict(keys=len(seen),unique_numeric_prefixes=len(seen),prefix_in_fma=len(in_archive),
                          prefix_with_license_field=len(tagged),artist_ids=len({labels[k][0] for k in tagged}))
    return dict(stage='metadata_only',sources=hashes,tree=TREE,prefix_counts=counts,
                selected=None,read_audio=False,read_annotation_rows=False,verified_window_alignment=False,
                interpretation='Numeric prefixes only. No claim of aligned excerpts, voice labels, rights, '
                 'independence or absent vocals. OpenMIC uses partial annotations on ten-second excerpts.')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--create',action='store_true')
    args=p.parse_args()
    result=audit()
    if args.create:save(OUT,result)
    require(read(OUT)==result)
    print(result['prefix_counts'],digest(OUT))
