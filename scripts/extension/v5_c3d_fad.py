
"""Pooled FAD and source bootstrap for the full C3d factorial outputs."""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from threadpoolctl import threadpool_limits

from scripts.extension.v5_c3c_harm import read,write_json
from scripts.extension.v5_c3d_guard_effects import BITS


class PooledFAD:
    """Exact weighted FAD with repeated clean embeddings compressed."""

    def __init__(self, clean, rendered):
        unique,self.inverse=np.unique(clean,return_inverse=True,axis=0)
        self.xx=unique@unique.T
        self.yy=rendered@rendered.T
        self.xy=unique@rendered.T

    def __call__(self, weights):
        total=weights.sum()
        if total<2:
            return np.nan
        counts=np.bincount(self.inverse,weights=weights,minlength=len(self.xx))
        ix=np.flatnonzero(counts)
        iy=np.flatnonzero(weights)
        wx,wy=counts[ix],weights[iy]
        px,py=wx/total,wy/total
        xx=self.xx[np.ix_(ix,ix)]
        yy=self.yy[np.ix_(iy,iy)]
        xy=self.xy[np.ix_(ix,iy)]
        x2,y2=px@xx@px,py@yy@py
        row,col=xy@py,px@xy
        cross=px@row
        centered=xy-row[:,None]-col[None,:]+cross
        trace=np.linalg.svd(np.sqrt(wx)[:,None]*centered*np.sqrt(wy)[None,:],compute_uv=False).sum()
        cov=(wx@np.diag(xx)+wy@np.diag(yy)-total*(x2+y2)-2*trace)/(total-1)
        return max(0,float(x2+y2-2*cross+cov))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run",type=Path,required=True)
    parser.add_argument("--draws",type=int,default=10_000)
    options=parser.parse_args()
    root=options.run/"c3d"
    paths=sorted((root/"clips").glob("*.json"))
    if len(paths)!=560:
        raise ValueError("Expected 560 complete perceptual C3d cases")
    rows=[read(path) for path in paths]
    selected={r["sample_id"]:r for r in rows}
    assert len(selected)==560
    arms=(*BITS,"A0","input","base_ctf")
    groups={
        "all":rows,
        "reverb":[r for r in rows if set(r["tags"])&{"small","big","mix","real"}],
        "non_reverb":[r for r in rows if not set(r["tags"])&{"small","big","mix","real"}],
        **{label:[r for r in rows if len(r["tags"])==n]
           for n,label in enumerate(("single","double","triple"),1)},
    }
    output={}
    with threadpool_limits(1):
        for group, cases in groups.items():
            if len(cases)<2:
                continue
            sources,inverse=np.unique([r["source_id"] for r in cases],return_inverse=True)
            draws=np.random.default_rng(42).multinomial(len(sources),np.full(len(sources),1/len(sources)),
                                                         size=options.draws)
            weights=np.concatenate((np.ones((1,len(sources)),dtype=np.int64),draws),axis=0)[:,inverse]
            clean=np.asarray([r["metrics"]["A0"]["clean_embedding"] for r in cases],dtype=np.float64)
            group_data=dict(clips=len(cases),sources=len(sources),arms={})
            baseline=None
            for arm in ("111",*(name for name in arms if name!="111")):
                generated=np.asarray([r["metrics"][arm]["embedding"] for r in cases],dtype=np.float64)
                measure=PooledFAD(clean,generated)
                values=np.array([measure(w) for w in weights])
                if arm=="111":
                    baseline=values
                paired=values-baseline
                group_data["arms"][arm]=dict(fad=float(values[0]),ci95=np.nanquantile(values[1:],[.025,.975]).tolist(),
                    delta_f111=float(paired[0]),delta_ci95=np.nanquantile(paired[1:],[.025,.975]).tolist())
                print(f"{group} {arm} FAD {values[0]:.7f}",flush=True)
            output[group]=group_data
            write_json(root/"factorial_fad.json",dict(draws=options.draws,seed=42,groups=output))
    print("Full factorial pooled FAD with paired source bootstrap complete",flush=True)


if __name__=="__main__":
    main()
