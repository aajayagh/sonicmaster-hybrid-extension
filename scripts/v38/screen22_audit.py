"""Verify the declared constructed cases without a Kaggle client, model or numerical library."""
import math

PANELS = {'r35':'dfa9a03a828a8b956de6b3b0c80a0f0d0b676eff47a2a09b4ac62fd28d7283c7',
          'r36':'7d76743b8ce8d0e7cc7bcd3177ad9e8c8d8e0ea6a39be10fd412e15621879a78'}
FAULTS = sorted(('source_pin','sparse_source','dense_source','missing_x','reverb','wrong_field_order',
                 'arm_swap','sparse_swap','missing_tag','mutated','rehashed'))


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def verify_result(data,spec,proof):
    require(data['protocol']==proof and spec['id']=='screen22' and spec['split']=='constructed'
            and data['stage']==spec['stage']=='fresh_guard_parity' and data['constructed_only'] is True
            and data['performance_scored'] is False and data['proposed'] is None,'scope')
    require(spec['sizes']==[11,40] and spec['panels']==PANELS and spec['faults']==FAULTS
            and spec['tolerance']==1e-10 and spec['draws']==10000 and spec['seed']==data['seed']==42,
            'settings')
    require([(c['panel'],c['sources']) for c in data['cases']]==
            [(k,n) for k in PANELS for n in spec['sizes']],'panel and source coverage')
    for c in data['cases']:
        p,d = (211,70) if c['panel']=='r35' else (213,72)
        require((c['policies'],c['direct'],c['routes'])==(p,d,141) and c['clips']==7*c['sources']
                and c['dense']==p*2*c['clips'] and c['lookups']==p*15 and c['comparisons']==8*15
                and c['rejected']==FAULTS,'case coverage')
        v = c['worst']
        require(type(v) in (int,float) and math.isfinite(v) and v>=0 and
                c['passed'] is (v <= spec['tolerance']),'numerical decision')
    require(data['passed'] is all(c['passed'] for c in data['cases']),'decision')
    return data['passed']
