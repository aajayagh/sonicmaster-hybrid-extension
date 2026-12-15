"""Audit file manifests and the published OpenMIC example splits, without media or item labels."""
import argparse
import csv
import hashlib
from itertools import combinations
import re
from . import fma_full_checksums as full, openmic_scope as scope
from .common import D, LOCAL, digest, read, save
from .fma_directory import catalog, require
from scripts.v37.remote import check

OUT = D/'openmic_collisions.json'
FILES = {
    'openmic-md5-e3': 'old_tests/data/checksums/openmic-2018-audio.csv',
    'openmic-md5-2-e4': 'tests/data/checksums/openmic-2018-audio.csv',
    'openmic-vgg-e4': 'old_tests/data/checksums/openmic-2018-vggish.csv',
    'openmic-vgg-2-e4': 'tests/data/checksums/openmic-2018-vggish.csv',
    'openmic-verify-e3': 'old_scripts/verify_dataset.py',
    'openmic-util-e3': 'openmic/util.py',
    'openmic-splitter-e4': 'scripts/openmic_split.py'
}


def parse(text, expected):
    rows = csv.reader(text.splitlines())
    require(next(rows, []) == ['', 'md5'])
    result = {}
    for row in rows:
        require(len(row) == 2)
        key, value = row
        require(key in expected and key not in result and re.fullmatch('[0-9a-f]{32}', value))
        result[key] = value
    require(result.keys() == expected)
    return result


def pairs(mapping):
    return {pair for group in full.group_index(mapping).values()
            for pair in combinations(sorted(group), 2)}


def report(left, right, audio, features, complete, excerpt, tagged):
    require(not left & right and left | right == audio.keys() == features.keys())
    identifiers = {k: int(k.split('_')[0]) for k in audio}
    require(len(set(identifiers.values())) == len(identifiers))
    require(set(identifiers.values()) <= complete.keys() == excerpt.keys())
    def join(table):
        return {k: table[v] for k, v in identifiers.items()}
    def counts(matches):
        tids = {identifiers[k] for pair in matches for k in pair}
        return dict(pairs=len(matches), ids=len(tids), ids_with_license_field=len(tids & tagged),
                    crossing_example_splits=sum((a in left) != (b in left) for a,b in matches))
    sets = dict(audio_file=pairs(audio), feature_file=pairs(features),
                fma_full=pairs(join(complete)), fma_large=pairs(join(excerpt)))
    panels = {k: counts(v) for k,v in sets.items()}
    panels['feature_and_full'] = counts(sets['feature_file'] & sets['fma_full'])
    panels['feature_and_large'] = counts(sets['feature_file'] & sets['fma_large'])
    panels['full_without_feature'] = counts(sets['fma_full'] - sets['feature_file'])
    panels['feature_without_full'] = counts(sets['feature_file'] - sets['fma_full'])
    return panels


def audit():
    check()
    base = LOCAL.parent/'sources'
    require(scope.audit() == read(scope.OUT))
    tree = read(base/'openmic-tree')
    blobs = {v['path']: v['sha'] for v in tree['tree'] if v['type'] == 'blob'}
    with (D/'source_checks.csv').open() as f:
        index = {v['id']: v for v in csv.DictReader(f)}
    hashes = {}
    comments = 'openmic-comments-24-e4'
    for key in (*FILES, comments):
        entry = index[key]
        path = base/key
        require(digest(path) == entry['sha256'] and path.stat().st_size == int(entry['bytes']))
        hashes[key] = entry['sha256']
        if key in FILES:
            require(entry['url'] == 'https://raw.githubusercontent.com/cosmir/openmic-2018/'+scope.TREE+'/'+FILES[key])
            content = path.read_bytes()
            header = b'blob '+str(len(content)).encode()+b'\0'
            require(hashlib.sha1(header+content).hexdigest() == blobs[FILES[key]])
    require(hashes['openmic-md5-e3'] == hashes['openmic-md5-2-e4'])
    require(hashes['openmic-vgg-e4'] == hashes['openmic-vgg-2-e4'])
    left,right = [set((base/('openmic-split-'+name)).read_text().splitlines()) for name in ('a','b')]
    audio,features = [parse((base/name).read_text(), left | right) for name in ('openmic-md5-e3','openmic-vgg-e4')]
    post, = [r for r in read(base/comments) if r['id'] == 418181630]
    require(post['html_url'] == 'https://github.com/cosmir/openmic-2018/issues/24#issuecomment-418181630')
    quoted = re.findall(r"'([0-9]{6}_[0-9]+)': \['([0-9]{6}_[0-9]+)'\]", post['body'])
    expected = pairs(features)
    require(len(quoted) == 2*len(expected) and set(quoted) == expected | {(b,a) for a,b in expected})
    require(full.verify() == read(full.OUT))
    _,item,stop = full.checksum_metadata()
    blob = (full.CACHE/'full.checksums-header-data').read_bytes()
    complete = full.short.parse(full.short.decode(blob,item,stop))
    excerpt,_ = full.short.load('large',2,False)
    directory,labels = catalog()
    require(directory.keys() == complete.keys())
    tagged = set(directory) & set(labels)
    panels = report(left,right,audio,features,complete,excerpt,tagged)
    return dict(scope='Published checksums and numeric ID joins only', git_tree=scope.TREE,
                inputs=hashes, partitions=digest(scope.OUT), fma=digest(full.OUT),
                sample_keys=len(audio), audio_digests=len(set(audio.values())),
                feature_digests=len(set(features.values())), issue_matches=True, comparisons=panels,
                opened_media=False, read_item_labels=False, inferred_offsets=False, cohort_selected=False,
                limits='Neither file equality nor ID agreement establishes alignment, rights or independence.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--record', action='store_true')
    args = parser.parse_args()
    data = audit()
    if args.record and not OUT.exists():
        save(OUT,data)
    require(data == read(OUT))
    print(digest(OUT), data['comparisons'])
