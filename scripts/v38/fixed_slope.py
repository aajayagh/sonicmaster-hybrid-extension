"""Optional corroboration on a future registered cohort. No fitting or selection on that cohort."""
import hashlib
import json
import math
from pathlib import Path
import re


def require(value, message):
    if not value:
        raise ValueError(message)


def private_runner():
    if not Path('/kaggle/working').is_dir():
        raise RuntimeError('Private Kaggle only')


def digest_order(keys):
    require(isinstance(keys,list) and all(isinstance(k,str) and k for k in keys),'key domain')
    require(len(keys)==len(set(keys)),'duplicate keys')
    return hashlib.sha256(json.dumps(keys,separators=(',',':')).encode()).hexdigest()


def validate(plan, proposal, controls, development_hash):
    """Metadata only. The R3 registration must bind the whole plan, including its slope."""
    require(set(plan)=={'method','candidate','controls','development','low','high','slope_hex'},
            'unexpected fields')
    require(plan['method']=='fixed_linear_contrasts_v1','method')
    require(re.fullmatch('[a-f0-9]{64}',development_hash) and plan['development']==development_hash,
            'wrong development evidence')
    require(plan['candidate']==proposal and proposal not in controls,'ambiguous proposal')
    require({'A0','M0'}<=set(controls) and plan['controls']==digest_order(controls),'control order')
    require(plan['low']!=plan['high'] and {plan['low'],plan['high']}<=set(controls),'brackets')
    slope=float.fromhex(plan['slope_hex'])
    require(math.isfinite(slope) and slope.hex()==plan['slope_hex'],'slope encoding')
    return slope


def from_development(result_bytes, spec):
    """Prepare at most one prospective corroboration using the archived maximizing pair."""
    private_runner()
    result=json.loads(result_bytes)
    require(result['version']==spec['run_id'] and result['technical']['passed'],'development binding')
    candidate=result['decision']['proposed']
    controls=spec['control_names']
    require(candidate in spec['alternatives'] and candidate in result['decision']['eligible'],
            'no eligible primary candidate')
    row=result['matched'][candidate]['simple']
    require(result['gates'][candidate]['passed'] and row['supported'] and row['conservative_lower']>0,
            'development thresholds')
    pair=row['mixture']
    points=result['systems']
    require(pair and {pair['left'],pair['right']}<=set(controls),'missing endpoints')
    lo,hi=sorted((pair['left'],pair['right']),key=lambda k:points[k]['pq'])
    l,r=points[lo],points[hi]
    # Endpoint-only support is still valid for the primary comparison.
    if not l['pq']<points[candidate]['pq']<r['pq']:
        return None
    slope=(r['ssim']-l['ssim'])/(r['pq']-l['pq'])
    check=hashlib.sha256(result_bytes).hexdigest()
    plan=dict(method='fixed_linear_contrasts_v1',candidate=candidate,controls=digest_order(controls),
              development=check,low=lo,high=hi,slope_hex=slope.hex())
    validate(plan,candidate,controls,check)
    return plan


def corroborate(registration, clip_keys, sources, scores, primary_gap, primary_weights_sha256):
    """Evaluate archived linear contrasts on exactly the primary paired source draws.

    scores[arm][name] contains a point, B resamples, every recording omission,
    then the registered delete-group values. The primary verdict stays external.
    """
    private_runner()
    import numpy as np
    from scripts.v37.frozen_stats import draw_weights,interval
    from .worker07 import matrix_hash

    require(registration['stage']=='independent_confirmation','wrong stage')
    require(registration['seed']==42 and registration['draws']==10000,'resampling')
    proposal,controls=registration['candidate'],registration['control_names']
    plan=registration['secondary_linear']
    b=validate(plan,proposal,controls,registration['development_result_sha256'])
    require(digest_order(clip_keys)==registration['ordered_clips_sha256'],'cohort order')
    require(len(sources)==len(clip_keys) and set(scores)==set(controls)|{proposal},'scored panel')
    require(all(isinstance(k,str) and k for k in sources),'source IDs')
    require(hashlib.sha256(json.dumps(sources,separators=(',',':')).encode()).hexdigest()==
            registration['source_sequence_sha256'],'source grouping')
    require(len(set(sources))>=3 and len(set(sources))==registration['sources'],'cohort size')
    weights,n,g=draw_weights(sources)
    require(matrix_hash(weights)==primary_weights_sha256,'paired multiplicities')
    require(len(weights)==10001+n+g,'draw layout')

    def column(a,key):
        v=np.asarray(scores[a][key],dtype=np.float64)
        require(v.shape==(len(weights),) and np.isfinite(v).all(),'unpaired scores')
        return v

    def check(x):
        require(np.isfinite(x).all(),'nonfinite contrast')
        item=interval(x,n,g,False)
        jack=x[10001:10001+n]
        ci=item['ci95']
        passed=bool(item['valid_draws']==10000 and ci is not None and np.isfinite(ci).all()
                    and np.ptp(x[1:10001])>0 and x[0]>0 and 0<ci[0]<=ci[1])
        return dict(interval=item,strict=passed,omit_min=float(jack.min()),omit_max=float(jack.max()),
                    nonpositive_omissions=int((jack<=0).sum()))

    pq,ssim=column(proposal,'pq'),column(proposal,'ssim')
    support=[check(pq-column(plan['low'],'pq')),check(column(plan['high'],'pq')-pq)]
    margins={a:check((ssim-column(a,'ssim'))-b*(pq-column(a,'pq'))) for a in controls}
    minimum=min(row['interval']['estimate'] for row in margins.values())
    if primary_gap['estimate'] is not None:
        require(minimum<=primary_gap['estimate']+1e-9,'inconsistent primary comparison')
    clear=bool(primary_gap['supported'] and primary_gap['estimate'] is not None
               and all(row['strict'] for row in support+list(margins.values())))
    return dict(secondary_only=True,support=support,contrasts=margins,minimum=minimum,
                weight_sha256=primary_weights_sha256,
                status='corroborated' if clear else 'inconclusive')
