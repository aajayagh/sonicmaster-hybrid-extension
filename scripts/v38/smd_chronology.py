"""Independent year and composer pass over all SMD and historical MAESTRO names.

Compare metadata only. A year disagreement never clears an entry.
"""
import argparse
from collections import Counter
import re

from . import smd_repertoire as rep
from .audit import require
from .common import D, check, digest, read, save

REPORT = D/'smd_chronology.json'
REVISION = 'db42aed8f1f976c3c6a85d85b8a99ea89067f59c'


def classification(a,b):
    if a & b:
        return 'shared_marker'
    if not a or not b:
        return 'missing_marker'
    kinds = {kind for kind, _ in a} & {kind for kind, _ in b}
    return 'different_number' if kinds - {'text'} else 'no_common_numbering'


def compare(names, history):
    """Do not filter either side by marker availability. Count each pair only once."""
    rep.smd.group_counts(names)
    recent = []
    for name in sorted(names):
        composer, work, _, date = name.split('_')
        recent.append((date[:4],rep.composers(composer),rep.terms(work)))
    prior = []
    for row in history:
        year = row['year']
        require(bool(re.fullmatch(r'[0-9]{4}',year)), 'year field')
        prior.append((year,rep.composers(row['canonical_composer']),rep.terms(row['canonical_title'])))
    pairs, earlier = {}, set()
    for i,(year,artists,markers) in enumerate(recent):
        for j,(date,authors,terms) in enumerate(prior):
            if artists & authors:
                if year==date:
                    pairs[i,j] = classification(markers,terms)
                if markers & terms:
                    earlier.add((i,j))

    # An independent join on the metadata columns catches duplicate counts for shared credits.
    index = {}
    for j,(year,authors,_) in enumerate(prior):
        for author in authors:
            index.setdefault((year,author),set()).add(j)
    joined = {(i,j) for i,(year,artists,_) in enumerate(recent)
              for artist in artists for j in index.get((year,artist),())}
    require(joined==set(pairs), 'year join')
    same_year = sum(n*Counter(x[0] for x in prior)[year]
                    for year,n in Counter(x[0] for x in recent).items())
    require(earlier & joined == {p for p,k in pairs.items() if k=='shared_marker'},'intersection')

    def counts(seq):
        return dict(pairs=len(seq),smd_names=len({i for i,j in seq}),
                    historical_entries=len({j for i,j in seq}))
    return dict(history=len(prior),all_pairs=len(prior)*len(recent),same_year=same_year,
                same_year_and_composer=counts(joined),
                by_year=dict(sorted(Counter(recent[i][0] for i,j in joined).items())),
                by_marker=dict(sorted(Counter(pairs.values()).items())),
                prior_work_rule=counts(earlier),both=counts(earlier & joined),
                either=counts(earlier | joined))


def inspect():
    check()
    sha = rep.bound(rep.REPORT, REVISION)
    old = read(rep.REPORT)
    require(old==rep.inspect(), 'prior report')
    names = rep.smd.catalog_keys((rep.smd.SOURCE/'smd-piano-site.html').read_text())
    rows = read(rep.PRIOR)['rows']
    for row in rows:
        require(row['audio_filename'].split('/')[0]==row['year'],'inconsistent year in manifest')
    panels = {role:compare(names,[row for row in rows if row['role']==role])
              for role in ('confirm','C5')}
    panels['union'] = compare(names,rows)
    for role,item in panels.items():
        prior = old['overlap'][role]
        require(prior['pairs']==item['prior_work_rule']['pairs'] and
                prior['pairs_same_year']==item['both']['pairs'] and
                prior['history_entries']==item['history'], 'changed predecessor')
    for key in ('either','both','prior_work_rule','same_year_and_composer'):
        require(panels['union'][key]['pairs']==sum(panels[r][key]['pairs'] for r in ('confirm','C5')),
                'partition mismatch')
    return dict(previous_sha256=sha,previous_revision=REVISION,inputs=old['inputs'],
                smd_names=len(names),comparisons=panels,
                scope='Text and catalog fields only. Each pair is counted once even for multiple credits. '
                      'Neither a match nor its absence identifies a performance or a recording.',
                audio_checked=False,cohort_selected=False,rights_cleared=False,performance_scores_used=False)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    opt = parser.parse_args()
    result = inspect()
    if not opt.check and not REPORT.exists():
        save(REPORT,result)
    require(read(REPORT)==result, 'changed chronology')
    print(digest(REPORT),result['comparisons']['union'])
