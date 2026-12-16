"""Screen SMD file labels against the 110 previously used MAESTRO entries.

No audio, feature matching, cohort choice or performance data. Hits refer to text.
"""
import argparse
from collections import Counter
import csv
import hashlib
import re
import unicodedata

from . import smd_directory as smd
from .audit import require
from .common import CACHE, D, R, ROOT, check, digest, git, read, save

REPORT = D/'smd_repertoire.json'
PRIOR = R/'external/maestro_manifest.json'
PROTOCOL = R/'protocol_external.json'
SOURCE = CACHE/'read/maestro.csv'
ORIGINAL = 'bdd787e44556b44b22f161bfa732da710004c633'
CATALOG = '2b2ea10f86bdb031c781551614e0ba54e7d96dce'
DOCS = ('maestro', 'maestro-paper', 'work', 'recording')
# Textual grouping conventions only. Do not resolve anonymous people.
SPELLING = {'rachmaninov': 'rachmaninoff', 'skryabin': 'scriabin'}
CODES = (
    ('bwv', r'\bbwv\s*0*(\d+)'),
    ('woo', r'\bwoo\s*0*(\d+)'),
    ('op', r'\bop(?:us)?[. ]*0*(\d+)'),
    ('kv', r'\bk(?:v)?[. ]*0*(\d+)'),
    ('hobxvi', r'\bhob[. ]*xvi(?:no|:|[. ])+\s*0*(\d+)'),
    ('hobxvii', r'\bhob[. ]*(?:xvii|0*17)(?:no|:|[. ])+\s*0*(\d+)'),
    ('sz', r'\bsz[. ]*0*(\d+)'),
)
# These strings are observed in the SMD directory. They are not a synonym dictionary.
PHRASES = ('laleggierezza', 'lecturedante', 'weinenklagensorgenzagen',
           'jeuxdeau', 'valsesnoblesetsentimentales')


def normalize(text):
    return ''.join(c for c in unicodedata.normalize('NFKD',text.casefold())
                   if not unicodedata.combining(c))


def composers(field):
    names = set()
    for part in field.split('/'):
        words = re.findall('[a-z]+',normalize(part))
        require(words,'missing composer')
        names.add(SPELLING.get(words[-1],words[-1]))
    return names


def terms(title):
    """Deliberately coarse. Op. 10 in two different pieces can still produce a flag."""
    text = normalize(title)
    codes = {(prefix,int(n)) for prefix,pattern in CODES for n in re.findall(pattern,text)}
    compact = re.sub('[^a-z]','',text)
    return codes | {('text',v) for v in PHRASES if v in compact}


def identities(composer,title):
    return {(name,code) for name in composers(composer) for code in terms(title)}


def labels(names):
    smd.group_counts(names)
    rows = []
    for name in sorted(names):
        composer,title,performer,day = name.split('_')
        keys = identities(composer,title)
        require(len(keys)==1,'unparsed or ambiguous SMD marker')
        rows.append((keys,day[:4],performer,(composer,re.sub(r'-[0-9]{2}$','',title))))
    return rows


def compare(labels,prior):
    """Count both margins and the number of pairs, independent of the order of either file."""
    old = [(identities(r['canonical_composer'],r['canonical_title']),r['year']) for r in prior]
    hits = {(i,j) for i,(a,_,_,_) in enumerate(labels) for j,(b,_) in enumerate(old) if a & b}
    a = {i for i,j in hits}
    b = {j for i,j in hits}
    return dict(history_entries=len(prior), history_with_marker=sum(bool(keys) for keys,_ in old),
                smd_names=len(a), history_names=len(b), pairs=len(hits),
                pairs_same_year=sum(labels[i][1]==old[j][1] for i,j in hits),
                by_marker_type=dict(sorted(Counter(next(iter(labels[i][0]))[1][0] for i in a).items())))


def verify_history(rows,metadata):
    table = {row['audio_filename']:row for row in metadata}
    require(len(table)==len(metadata)==1276, 'MAESTRO metadata')
    require(Counter(row['role'] for row in rows)=={'confirm':60,'C5':50},'history coverage')
    require(len(set(row['source_id'] for row in rows))==len(rows),'duplicate prior ID')
    for row in rows:
        name = row['audio_filename']
        expected = 'maestro_'+hashlib.sha256(name.encode()).hexdigest()[:16]
        require(name in table and row['source_id']==expected and row['split']=='train' and
                all(row[k]==v for k,v in table[name].items()),'historical entry changed')


def bound(path,rev):
    key = str(path.relative_to(ROOT))
    require(git('rev-parse',rev+':'+key)==git('rev-parse','HEAD:'+key)==git('hash-object',key),
            'changed catalog evidence')
    return digest(path)


def inspect():
    check()
    proofs = dict(smd=bound(smd.REPORT,CATALOG),manifest=bound(PRIOR,ORIGINAL),
                  protocol=bound(PROTOCOL,ORIGINAL))
    info = read(smd.REPORT)
    require(info==smd.inspect(),'SMD directory drift')
    sources = {'r3-works-'+name+'.html':digest(smd.SOURCE/('r3-works-'+name+'.html')) for name in DOCS}
    protocol,prior = read(PROTOCOL),read(PRIOR)
    require(prior['protocol']==protocol and not SOURCE.is_symlink() and
            digest(SOURCE)==protocol['metadata_sha256'],'MAESTRO registration')
    with SOURCE.open(newline='') as f:
        verify_history(prior['rows'],list(csv.DictReader(f)))
    names = smd.catalog_keys((smd.SOURCE/'smd-piano-site.html').read_text())
    items = labels(names)
    require(len(items)==info['catalog']['distinct_names']==50,'file count')
    sizes = Counter(stem for _,_,_,stem in items)
    markers = Counter(next(iter(keys)) for keys,_,_,_ in items)
    people = {key:{p for keys,_,p,_ in items if key in keys} for key in markers}
    panels = {role:compare(items,[r for r in prior['rows'] if r['role']==role])
              for role in ('confirm','C5')}
    panels['union'] = compare(items,prior['rows'])
    require(panels['union']['pairs']==panels['confirm']['pairs']+panels['C5']['pairs'],
            'nonadditive pair counts')
    return dict(inputs=dict(proofs,metadata=digest(SOURCE),documents=sources),
                file_stems=len(items),without_final_dash_number=len(sizes),
                suffix_group_sizes=sorted(sizes.values(), reverse=True),
                composer_marker_groups=len(markers),marker_group_sizes=sorted(markers.values(),reverse=True),
                markers_with_multiple_player_codes=sum(len(x)>1 for x in people.values()),
                overlap=panels,scope='Catalog text only. A marker can cover different pieces. Unmatched entries remain unresolved.',
                audio_checked=False,cohort_selected=False,rights_cleared=False,performance_scores_used=False)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    result = inspect()
    if not args.check and not REPORT.exists():
        save(REPORT,result)
    require(read(REPORT)==result,'SMD repertoire report changed')
    print(digest(REPORT),result['overlap'])
