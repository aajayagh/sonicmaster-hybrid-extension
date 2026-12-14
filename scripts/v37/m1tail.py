"""Auxiliary loss distributions on the already frozen M1 render, with no model forward pass."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import time
from zipfile import ZipFile

import numpy as np
from threadpoolctl import threadpool_limits
import torch

from scripts.extension.v4_losses import MultiResSTFTLoss
from .m2tail import tails
from .paired import draw_weights,interval
from .transfer import validate_audio
from .worker import N,OUT,array,read,save,sha,single,verify


def summarize(cases,arms):
    weights,n,g=draw_weights([r['source_id'] for r in cases])
    def ci(x):
        return interval(x,n,g,False)
    def ratio(numerator,denominator):
        den=weights@denominator
        if den[0]<=0:
            return dict(estimate=None,ci95=None,reason='undefined denominator')
        r=np.divide(weights@numerator,den,out=np.full(len(den),np.nan),where=den>0)
        return {**ci(r),'undefined_draws':int((den[1:10001]<=0).sum())}
    loss={key:np.array([r[key] for r in cases]) for key in ['A0','M0',*arms]}
    h0=loss['M0']-loss['A0']
    p0,c0=tails(weights,h0)
    wins=h0<0
    losses=h0>0
    result={}
    for arm in arms:
        h=loss[arm]-loss['A0']
        diff=h-h0
        p,c=tails(weights,h)
        result[arm]=dict(mrstft=ci(weights@loss[arm]/weights.sum(axis=1)),delta=ci(weights@diff/weights.sum(axis=1)),
            relative_improvement=ci(1-(weights@loss[arm])/(weights@loss['M0'])),
            p95=ci(p),cvar90=ci(c),p95_minus_m0=ci(p-p0),cvar90_minus_m0=ci(c-c0),
            gain_retained=ratio(np.maximum(-h,0)*wins,np.maximum(-h0,0)),
            harm_removed=ratio((h0-np.maximum(h,0))*losses,np.maximum(h0,0)),
            win_to_loss=int((wins & (h>0)).sum()),loss_to_win=int((losses & (h<0)).sum()))
    return dict(sources=n,clips=len(cases),draws=10000,seed=42,tail_clips=56,arms=result)


@torch.inference_mode()
def main():
    torch.set_num_threads(3)
    start=time.monotonic()
    rows,ref,_,_,_=verify()
    ids=[r['sample_id'] for r in rows]
    protocol=read(Path('m1tail.json'))
    lock=read(Path('tail_inputs.json'))
    manifest=single('m1_manifest.json')
    assert sha(manifest)==lock['manifest'] and sha(Path('tail_cases.json'))==lock['baseline']
    m=read(manifest)
    assert m['ids']==ids and m['arms']==protocol['arms']
    assert m['a1']==protocol['a1']==sha(Path('A1.json'))
    assert m['protocol']==protocol['env']==sha(Path('env.json'))
    prior=read(Path('tail_cases.json'))
    assert prior['protocol']==protocol['parent'] and prior['torch_version']==str(torch.__version__)
    cases=[{k:r[k] for k in ['source_id','sample_id','A0','M0']} for r in prior['cases']]
    assert [r['sample_id'] for r in cases]==ids
    assert [r['source_id'] for r in cases]==[r['source_id'] for r in rows]
    criterion=MultiResSTFTLoss()
    def tensor(w):
        return torch.from_numpy(w.T.copy())[None]
    for arm in m['arms']:
        with ZipFile(single('m1_'+arm+'.zip')) as stream:
            assert sorted(stream.namelist())==sorted(sid+'.flac' for sid in ids)
            for i,row in enumerate(cases):
                sid,src=row['sample_id'],row['source_id']
                raw=stream.read(sid+'.flac')
                assert sha256(raw).hexdigest()==m['files'][arm][sid]
                validate_audio(raw)
                c=tensor(array(ref/(src+'_clean.flac'),N))
                row[arm]=float(criterion(tensor(array(BytesIO(raw),N)),c).item())
                if (i+1)%80==0:
                    print('M1 loss',arm,i+1,flush=True)
    report=summarize(cases,m['arms'])
    report['endpoint_max_abs']={}
    for key in ('ola','r0_vs_F111','r1_vs_F000','r1_vs_S','r1_vs_A0'):
        measurements=np.asarray([m['checks'][sid][key] for sid in ids])
        assert np.isfinite(measurements).all() and np.all(measurements>=0)
        report['endpoint_max_abs'][key]=dict(maximum=float(measurements.max()),
            median=float(np.median(measurements)),p95=float(np.quantile(measurements,.95)),
            largest_id=ids[int(measurements.argmax())])
    save(OUT/'m1_tail.json',dict(summary=report,cases=cases,inputs=lock,protocol=sha(Path('m1tail.json')),
        torch_version=str(torch.__version__),seconds=time.monotonic()-start,diagnostic_only=True))


if __name__=='__main__':
    with threadpool_limits(1):
        main()
