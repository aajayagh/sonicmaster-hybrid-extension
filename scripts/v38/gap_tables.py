"""Format a reviewed R33 record for the supplement. Never read a running job or a partial panel."""
from .eligibility import require
from .followup_tables import review_hash
from .make_tables import LINE, SOURCES, committed, fmt, interval_item

LABELS = dict(D='Direct', F='Frozen mixture', E='Fixed endpoints', M='All controls')


def format_gaps(data):
    rows = []
    for code, label in LABELS.items():
        item = data['cases'][code]
        require(('bca95' in item) == (code != 'E'), 'interval family')
        rows.append(' & '.join((label,fmt(item['point'],6),str(item['support']),
                    str(item['nonpositive']),interval_item(item,'percentile95',6),
                    interval_item(item,'bca95',6) if code!='E' else r'\textemdash'))+LINE)
    info = data['decomposition']
    partition = info['reasons']
    require(sum(partition.values()) == info['losses'] == data['cases']['M']['nonpositive'] and
            info['reversals'] + partition['fixed_nonpositive'] == info['losses'], 'signs')
    require(info['support_lost'] + data['cases']['E']['support'] == data['draws'], 'brackets')
    values = dict(Losses=info['losses'], Reversals=info['reversals'], Unavailable=info['support_lost'],
                  Already=partition['fixed_nonpositive'], Outside=partition['unsupported'],
                  Retuned=partition['retuned'], Replaced=partition['reoptimized'], Changed=info['switched'],
                  Strict=info['strict_gain'], FixedSupport=data['cases']['E']['support'],
                  DirectPQ=interval_item(data['diagnostic']['D_pq'],'percentile95',6),
                  FrozenPQ=interval_item(data['diagnostic']['F_pq'],'percentile95',6),
                  FrozenInterval=interval_item(data['cases']['F'],'percentile95',6),
                  FixedInterval=interval_item(data['cases']['E'],'percentile95',6))
    return '\n'.join(rows)+'\n', {'scRematch'+k:str(v) for k,v in values.items()}


def check_interpretation(data):
    """Reject a manuscript whose fixed prose no longer matches the reviewed example."""
    for k in ('F_pq','D_pq'):
        delta = data['diagnostic'][k]
        bounds = delta['percentile95']
        require(delta['support']==data['draws'] and bounds is not None and
                len(bounds)==2 and bounds[0]<0<bounds[1], 'incomplete PQ difference')
    for k in 'DFM':
        case = data['cases'][k]
        for method in ('percentile95','bca95'):
            ci = case[method]
            require(ci is not None and len(ci)==2 and ci[0]<=ci[1] and
                    (ci[0]<0<ci[1] if k=='M' else ci[0]>0), 'interval interpretation')
    require(data['decomposition']['reasons']['retuned']==0 and
            0<data['cases']['E']['support']<data['draws'], 'feasibility narrative')


def reviewed(load=committed, ledger=SOURCES):
    """Require the published-in-branch repair, failure, independent review and predecessor hashes."""
    review_hash('r33')
    original, failed, spec, receipt, data = (load('r33', k) for k in
            ('protocol','failure','repair','receipt','result'))
    repair = spec['repair']
    require(failed['revision'] == repair['registration'] == ledger['r33','protocol'][1] and
            failed['protocol'] == repair['original'] == ledger['r33','protocol'][2], 'original')
    require(failed['status']=='ERROR' and failed['output_files']==0 and
            receipt['prior_error']==repair['failure']==ledger['r33','failure'][2], 'failure')
    require(all(spec[k]==v for k,v in original.items() if k not in ('compute','payload','registered_vn')),
            'scientific change')
    proof = receipt['proof']
    require(proof['protocol'] == data['protocol'] == ledger['r33','repair'][2] and
            proof['revision'] == receipt['protocol_commit'] == ledger['r33','repair'][1] and
            proof['payload'] == ledger['r33','result'][2], 'repair')
    require(proof['extra'] == spec['attachment']['sha'] and proof['weights'] == spec['weights'] and
            proof['meta'] == spec['clean_manifest'] and receipt['remote']['ref'] == spec['compute']['ref'],
            'input checks')
    for tag, group in spec['parent'].items():
        require(review_hash(tag)==spec['reviews'][tag], 'predecessor review')
        for field, expected in group.items():
            load(tag,field)
            require(ledger[tag,field][2]==expected,'predecessor file')
    prior = load('r23','result')
    old = prior['matched']['shape23']['simple']
    direct = prior['paired_contrasts']['shape23_minus_sum23']['ssim']
    cases = data['cases']
    require(data['passed'] and data['new_variants']==0 and data['constructed']==5 and
            data['weights']==spec['weights'] and data['decision']==spec['decision']==
            dict(status='diagnostic_only',eligible=[],proposed=None), 'diagnostic status')
    require(data['parent']==spec['parent'] and spec['fixed']==old['mixture'] and
            spec['control_names']==load('r23','protocol')['control_names'], 'original comparison')
    require((data['sources'],data['clips'],data['draws'],data['seed'])==(80,560,10000,42) and
            all(cases[k]['support']==data['draws'] for k in 'DFM') and
            all(len(cases[k]['omit'])==80 for k in LABELS),'resampling')
    def same(a,b):
        return all(abs(x-y)<=spec['technical']['tolerance'] for x,y in zip(a,b,strict=True))
    require(same([cases['D']['point'], *cases['D']['bca95']],
                 [direct['estimate'], *direct['ci95']]), 'direct replication')
    require(same([cases['M']['point'], *cases['M']['percentile95'], *cases['M']['omit']],
                 [old['estimate'], *old['conditional_ci95'], *old['leave_source_out'].values()]),
            'matched replication')
    require(same([cases[k]['point'] for k in 'FE'], [old['estimate']]*2), 'frozen points')
    check_interpretation(data)
    return format_gaps(data)
