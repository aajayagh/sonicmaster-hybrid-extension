"""Generate presentation tables from audited matched-gap records, without recomputing estimates."""
import argparse
import csv
import io

from . import repair33 as run
from .audit import hold, require
from .audit33 import verify_result
from .common import check, digest, read


def checked():
    check()
    spec, result, receipt = (read(run.RUN/(name+'.json')) for name in ('repair','result','receipt'))
    proof = receipt['proof']
    require(run.PROOF == digest(run.REGISTRATION) == proof['protocol'] == result['protocol'], 'registration')
    require(receipt['protocol_commit'] == proof['revision'] == run.original.design.source.revision(run.REGISTRATION),
            'revision')
    require(proof['payload'] == digest(run.RUN/'result.json') and proof['extra'] == spec['attachment']['sha']
            and proof['weights'] == spec['weights'], 'measurements')
    require(digest(run.RUN/'protocol.json') == run.original.PROOF == spec['repair']['original']
            and digest(run.FAILURE) == spec['repair']['failure'] == receipt['prior_error'], 'correction')
    require(receipt['stage'] == read(run.RUN.parent/'r25/receipt.json')['stage'] and
            proof['meta'] == receipt['stage']['manifest'] == spec['clean_manifest'], 'private store')
    require(receipt['remote']['ref'] == run.REF and receipt['remote']['private'] and
            not receipt['remote']['internet'] and not receipt['remote']['gpu'] and
            0 < proof['elapsed'] <= 3600*spec['compute']['cpu_hours_max'], 'compute')
    for tag, items in spec['parent'].items():
        for k, h in items.items():
            require(digest(run.RUN.parent/tag/(k+'.json')) == h,'parent')
    verify_result(result,spec)
    return result


def table(header, rows):
    f = io.StringIO()
    out = csv.writer(f,lineterminator='\n')
    out.writerow(header)
    for row in rows:
        require(len(row) == len(header),'column count')
        out.writerow(row)
    return f.getvalue().encode()


def export(data):
    info = data['decomposition']
    series = {**data['cases'], **info['increments'], **data['diagnostic']}
    require(len(series) == 12, 'row count')
    estimates = []
    for name, item in series.items():
        limits = item['percentile95'] or [None,None]
        bca = item.get('bca95') or [None,None]
        estimates.append([name, item['point'], item['support'], item['nonpositive'], *limits,
                          'bca95' in item, *bca, item['omit'].count(None)])
    out = {'gap_intervals.csv':table(['quantity','point','supported_draws','nonpositive_draws',
            'percentile_lo','percentile_hi','bca_requested','bca_lo','bca_hi','missing_omissions'],estimates)}
    out['gap_omissions.csv'] = table(['omission_index',*series,'left','right'],(
        [i, *[item['omit'][i] for item in series.values()], *pair]
        for i, pair in enumerate(info['omission_pairs'])))
    out['gap_signs.csv'] = table(['D','F','E','M','draws'],(
        [*label.split('/'), n] for label,n in sorted(info['signs'].items())))
    out['gap_optimizers.csv'] = table(['left','right','draws','nonpositive_draws'],(
        [r['left'],r['right'],r['draws'],r['nonpositive']] for r in info['optimizer']))
    out['gap_partition.csv'] = table(['condition','draws','denominator'],(
        [k,v,info['losses']] for k,v in info['reasons'].items()))
    return out


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    args = parser.parse_args()
    for name, payload in export(checked()).items():
        path = run.RUN/name
        if args.check:
            require(path.read_bytes() == payload,'table changed')
        else:
            hold(path,payload)
        print(name,len(payload.splitlines())-1,digest(path))
