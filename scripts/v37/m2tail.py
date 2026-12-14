"""Registered descriptive M2 retention and tail losses. Only previously computed decisions are used."""
from pathlib import Path
import time
from zipfile import ZipFile

import numpy as np
from threadpoolctl import threadpool_limits
import torch

from scripts.extension.v4_losses import MultiResSTFTLoss
from .export import float_wave, gates
from .paired import draw_weights, interval
from .worker import M0, N, OUT, TMP, array, read, save, sha, single, verify, wave24


def tails(w,harm):
    order=np.argsort(harm,kind='stable')
    sorted_h=harm[order]
    values=[]
    for weights in w:
        sample=np.repeat(sorted_h,weights[order].astype(np.int64))
        count=(len(sample)+9)//10
        values.append((np.quantile(sample,.95),sample[-count:].mean()))
    return np.asarray(values).T


def analyze(rows):
    sources=[r['source_id'] for r in rows]
    w,n,g=draw_weights(sources)
    def ci(x):
        return interval(x,n,g,False)
    def fraction(a,b):
        den=w@b
        values=np.divide(w@a,den,out=np.full(len(den),np.nan),where=den>0)
        if not np.isfinite(values[0]):
            return dict(estimate=None,ci95=None,reason='zero denominator')
        return {**ci(values), 'undefined_draws':int((den[1:10001]==0).sum())}
    loss={a:np.asarray([r[a] for r in rows],dtype=float) for a in ('A0','M0','M2')}
    assert all(np.isfinite(v).all() for v in loss.values())
    switch=np.asarray([r['switched'] for r in rows],dtype=bool)
    assert np.array_equal(loss['M2'],np.where(switch,loss['A0'],loss['M0']))
    h0,h2=[loss[a]-loss['A0'] for a in ('M0','M2')]
    totals=w.sum(axis=1)
    p0,c0=tails(w,h0)
    p2,c2=tails(w,h2)
    gain=np.maximum(-h0,0)
    harm=np.maximum(h0,0)
    return dict(sources=n,clips=len(rows),tail_clips=(len(rows)+9)//10,draws=10000,seed=42,
        switched=int(switch.sum()),switch_fraction=ci((w@switch.astype(float))/totals),
        wins=int((h0<0).sum()),losses=int((h0>0).sum()),ties=int((h0==0).sum()),
        gain_retained=fraction(gain*(~switch),gain),harm_removed=fraction(harm*switch,harm),
        mrstft={k:ci((w@v)/totals) for k,v in loss.items()},
        m2_minus_m0=ci(w@(h2-h0)/totals),relative_improvement=ci(1-(w@loss['M2'])/(w@loss['M0'])),
        p95=dict(M0=ci(p0),M2=ci(p2),delta=ci(p2-p0)),
        cvar90=dict(M0=ci(c0),M2=ci(c2),delta=ci(c2-c0)))


@torch.inference_mode()
def main():
    torch.set_num_threads(3)
    begin=time.monotonic()
    gates()
    rows,ref,teacher,_,_=verify()
    protocol=read(Path('m2tail.json'))
    receipt=single('panel3/receipt.json')
    assert sha(receipt)==protocol['m2_receipt']
    assert sha(single('parity0.json'))==protocol['render']
    assert sha(Path('env.json'))==protocol['routing'] and sha(Path('A1.json'))==protocol['a1']
    meta=read(receipt)
    for name,h in meta['scores'].items():
        assert sha(receipt.parent/name)==h
    assert read(receipt.parent/'pq.json')['ids']==[r['sample_id'] for r in rows]
    ledger=read(single('parity0.json'))['records']
    use=set(meta['switched'])
    assert sorted(use)==sorted(sid for sid,r in ledger.items() if r[M0]['u']>=.5)
    criterion=MultiResSTFTLoss()
    def tensor(x):
        return torch.from_numpy(x.T.copy())[None]
    result=[]
    temp=TMP/'m2-decoded.flac'
    with ZipFile(single('float0.zip')) as archive:
        for i,row in enumerate(rows):
            sid=row['sample_id']
            path=teacher/row['a0_path']
            assert sha(path)==row['a0_sha256']
            s=array(path,N)
            clean=tensor(array(ref/(row['source_id']+'_clean.flac'),N))
            wave24(temp,float_wave(archive,ledger,M0,sid))
            m0=array(temp,N)
            if sid in use:
                wave24(temp,s)
                assert np.array_equal(s,array(temp,N))
            a,b=[float(criterion(tensor(x),clean).item()) for x in (s,m0)]
            result.append(dict(sample_id=sid,source_id=row['source_id'],switched=sid in use,A0=a,M0=b,M2=a if sid in use else b))
            if (i+1)%40==0:
                print('M2 loss',i+1,flush=True)
    summary=analyze(result)
    save(OUT/'m2_tail.json',dict(summary=summary,cases=result,protocol=sha(Path('m2tail.json')),build=read(Path('build.json')),
         seconds=time.monotonic()-begin,torch_version=str(torch.__version__),diagnostic_only=True))


if __name__=='__main__':
    with threadpool_limits(1):
        main()
