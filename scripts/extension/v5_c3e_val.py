
"""Validate frozen clip-level fallback policies on the complete 560-clip Val renders."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from scripts.extension.v5_c3c_harm import read,write_csv,write_json
from scripts.extension.v5_c3d_score import pooled_fad
from scripts.extension.v5_c3e_risk import arm_features


def paired_relative(reference,output,clusters,draws):
    left=draws@np.bincount(clusters,weights=reference)
    right=draws@np.bincount(clusters,weights=output)
    return {"reduction":float(1-output.sum()/reference.sum()),
            "ci95":np.quantile(1-right/left,[.025,.975]).tolist()}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run",type=Path,required=True)
    args=parser.parse_args()
    run=args.run
    c3e=run/"c3e"
    training=[json.loads(line) for path in sorted((c3e/"fold_outputs").glob("fold_*/clips.jsonl"))
              for line in path.read_text(encoding="utf8").splitlines()]
    assert len(training)==2940
    cases=[read(path) for path in sorted((run/"c3d/clips").glob("*.json"))]
    if len(cases)!=560 or "pq" not in cases[0]["metrics"]["111"]:
        raise ValueError("Independent full-length Val scoring requires 560 PQ and CLAP cases")
    train_sources={row["source_id"] for row in training}
    val_sources={row["source_id"] for row in cases}
    assert len(train_sources)==420 and len(val_sources)==80 and not val_sources.intersection(train_sources)
    targets=np.array([row["losses"]["111"]-row["losses"]["A0"] for row in training])
    training_features=list(zip(*(arm_features(row) for row in training),strict=True))
    val_features=list(zip(*(arm_features(row) for row in cases),strict=True))
    losses=[{"A0":c["metrics"]["A0"]["mrstft"],"111":c["metrics"]["111"]["mrstft"]} for c in cases]
    a0=np.array([pair["A0"] for pair in losses])
    m0=np.array([pair["111"] for pair in losses])
    harm=m0-a0
    clusters=np.searchsorted(sorted(val_sources),[row["source_id"] for row in cases])
    draws=np.random.default_rng(42).multinomial(80,np.full(80,1/80),size=10_000)
    records=[]
    candidate_policies=[]
    oof_calibration={}
    with (c3e/"oof_predictions.csv").open(encoding="utf8",newline="") as stream:
        for row in csv.DictReader(stream):
            oof_calibration.setdefault(row["feature"],[]).append(float(row["estimated_harm"]))
    for values in oof_calibration.values():
        assert len(values)==2940
    with threadpool_limits(2):
        clean_emb=np.array([row["metrics"]["A0"]["clean_embedding"] for row in cases])
        emb0=np.array([row["metrics"]["111"]["embedding"] for row in cases])
        a0_emb=np.array([row["metrics"]["A0"]["embedding"] for row in cases])
        m0_pq=np.array([row["metrics"]["111"]["pq"] for row in cases])
        a0_pq=np.array([row["metrics"]["A0"]["pq"] for row in cases])
        m0_fad=pooled_fad(clean_emb,emb0)
        for index,(train,val) in enumerate(zip(training_features,val_features,strict=True)):
            risk=make_pipeline(StandardScaler(),Ridge(alpha=1.0)).fit(np.asarray(train),targets)
            calibration=oof_calibration[f"R{index}"]
            predicted=risk.predict(np.asarray(val))
            for nominal in (.1,.25,.5,.75,.9):
                threshold=float(np.quantile(calibration,nominal))
                mask=predicted<=threshold
                candidate_policies.append((f"R{index}",nominal,threshold,mask,predicted))
        for name,nominal,threshold,mask,_predicted in candidate_policies:
            chosen=np.where(mask,m0,a0)
            pq=float(np.where(mask,m0_pq,a0_pq).mean())
            fad=pooled_fad(clean_emb,np.where(mask[:,None],emb0,a0_emb))
            stats=paired_relative(m0,chosen,clusters,draws)
            pq_loss=pq-float(m0_pq.mean())
            fad_loss=fad-m0_fad
            guards={}
            for i,row in enumerate(cases):
                inputs=row["metrics"]["input"]["errors"]
                a0_errors=row["metrics"]["A0"]["errors"]
                output=row["metrics"]["111" if mask[i] else "A0"]["errors"]
                for tag,amount in inputs.items():
                    if tag in a0_errors and tag in output:
                        totals=guards.setdefault(tag,[0,0,0])
                        totals[0]+=output[tag]-a0_errors[tag]
                        totals[1]+=amount
                        totals[2]+=1
            failures=sorted(tag for tag,(num,den,count) in guards.items() if count>=10 and den>0 and num/den>.05)
            ssim=float(np.mean([row["metrics"]["111" if use_v5 else "A0"]["ssim"] for row,use_v5 in zip(cases,mask,strict=True)]))
            kl=float(np.mean([row["metrics"]["111" if use_v5 else "A0"]["kl1000"] for row,use_v5 in zip(cases,mask,strict=True)]))
            records.append(dict(model=name,train_nominal_coverage=nominal,train_threshold=threshold,
                val_coverage=float(mask.mean()),mean_mrstft=float(chosen.mean()),
                relative_gain=stats["reduction"],ci_low=stats["ci95"][0],ci_high=stats["ci95"][1],
                pq_delta=pq_loss,fad_delta=fad_loss,ssim=ssim,kl1000=kl,guard_failures=";".join(failures),
                former_wins_retained=float((mask&(harm<0)).sum()/max(1,(harm<0).sum()))))
    a0_kl=np.mean([row["metrics"]["A0"]["kl1000"] for row in cases])
    a0_ssim=np.mean([row["metrics"]["A0"]["ssim"] for row in cases])
    passing=[r for r in records if not r["guard_failures"] and r["kl1000"]<=1.05*a0_kl
             and r["ssim"]>=a0_ssim+.12 and r["ci_low"]>0 and r["pq_delta"]>=-.01 and r["fad_delta"]<=.005]
    target=run/"methods"
    target.mkdir(exist_ok=True)
    write_csv(target/"clip_routing.csv",records)
    candidate=min(passing,key=lambda row:row["mean_mrstft"]) if passing else None
    write_json(target/"clip_routing_screen.json",dict(clips=560,sources=80,selection=candidate,
               independent_confirmation="pending" if candidate else "no passing clip-level policy",
               official_test="locked"))
    print("Matched full-length routing screen written",flush=True)


if __name__=="__main__":
    main()
