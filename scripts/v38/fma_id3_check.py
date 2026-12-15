"""Compare reported tag issues with public directory identifiers. Never select or read music."""
import argparse
import csv
import re
from .fma_directory import require, catalog
from .openmic_scope import partition
from .common import D, LOCAL, read, digest, save
from scripts.v37.remote import check

OUT = D / 'fma_id3_check.json'


def inspect():
    check()
    base = LOCAL.parent/'sources'
    names = ['fma-issue27-h','fma-issue27-comments-h','fma-id3-flags-h',
             'openmic-pin-readme','openmic-split-a','openmic-split-b']
    with (D/'source_checks.csv').open() as stream:
        entries = {x['id']:x for x in csv.DictReader(stream)}
    bindings = {k:digest(base/k) for k in names}
    require(all(v == entries[k]['sha256'] for k,v in bindings.items()))
    issue = read(base/names[0])
    require(issue['number'] == 27 and entries[names[2]]['url'] in issue['body'])
    report = read(base/names[2])
    require(all(re.fullmatch('[0-9]{6}', k) for k in report))
    declared = {int(k) for k in report}
    errata = (base/names[3]).read_text().split('## Errata')[1].split('Of the 41k')[0]
    affected = {int(k) for k in re.findall("'([0-9]{6})'",errata)}
    require(len(affected) == 10)
    left,right = [partition((base/k).read_text()) for k in names[4:]]
    require(not left & right and len(left | right) == 20000)
    scope,labels = catalog()
    def counts(ids):
        return dict(reported=len(ids), in_directory=len(ids & scope.keys()),
                    in_license_fields=len(ids & scope.keys() & labels.keys()),
                    openmic_names=len(ids & (left | right)),
                    openmic_and_fields=len(ids & (left | right) & scope.keys() & labels.keys()))
    return dict(inputs=bindings, registry_issue=counts(declared), annotation_errata=counts(affected),
                both=counts(affected & declared), audio_read=False, cohort_selected=False,
                note='Reported parsing issue and errata, not a file validity test. No per-clip labels used.')


if __name__ == '__main__':
    args=argparse.ArgumentParser()
    args.add_argument('--record',action='store_true')
    opt=args.parse_args()
    result=inspect()
    if opt.record and not OUT.exists():
        save(OUT,result)
    require(result==read(OUT))
    print(digest(OUT), {k:result[k] for k in ('registry_issue','annotation_errata','both')})
