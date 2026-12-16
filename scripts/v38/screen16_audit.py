"""Read back numerical receipts on the coordinator. No audio or synthesis."""
import math

from . import screen16_dispatch as job
from .audit import require
from .screen_offline import preserve


def verify_result(data,spec):
    require(data['protocol']==job.PROOF and data['stage']==spec['stage']=='stereo_roundtrip','binding')
    require(data['constructed_only'] is True and data['performance_scored'] is False
            and data['proposed'] is None,'scope')
    require([[c['kind'],c['n']] for c in data['cases']]==spec['plans']==job.PLANS,'cases')
    for c in data['cases']:
        label=c['kind']
        require(list(c['modes'])==spec['modes']==job.MODES,'mode order')
        require(type(c['contracted']) is int and 0<=c['contracted']<=24 and
                0<=c['min_alpha']<=1 and (c['min_alpha']<1)==bool(c['contracted']),'contraction')
        for mode,row in c['modes'].items():
            require(type(row['clip_count']) is int and 0<=row['clip_count']<=2*c['n'],'clip count')
            require(all(math.isfinite(row[k]) and row[k]>=0 for k in
                        ('energy','covariance','peak_db','exchange','pcm_error','after_inverse','after_export')),
                    'finite errors')
            require(max(row['after_inverse'],row['after_export'],row['covariance'])<=1+spec['wave'],'distance')
            ok=(row['energy']<=spec['pre'] and row['peak_db']<=4+spec['pre']
                and row['exchange']<=spec['wave'] and row['pcm_error']<=spec['pcm'])
            require((row['identity'] is not None)==(label in ('silent','identity')),'identity mask')
            if row['identity'] is not None:
                ok=ok and 0<=row['identity']<=spec['wave']
            if mode!='free':
                ok=ok and row['covariance']<=spec['pre']
            if label=='overload':
                ok=ok and row['clip_count']>0
            if label=='silent':
                ok=ok and row['after_export']==0.
            require(row['passed'] is ok,'cell disposition')
        require(c['passed'] is all(r['passed'] for r in c['modes'].values()),'fixture disposition')
    require(data['passed'] is all(c['passed'] for c in data['cases']),'technical disposition')
    return data['passed']


if __name__=='__main__':
    preserve(job,verify_result)
