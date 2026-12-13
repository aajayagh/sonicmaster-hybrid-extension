
"""Evaluate C3e risk and routing with paired source-held-out predictions."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression, QuantileRegressor, Ridge
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.model_selection import GroupKFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from scipy.stats import spearmanr

from scripts.extension.v5_c3c_harm import write_csv,write_json


def arm_features(data):
    f=data["features"]
    return (f["R0"], f["R1"], f["R2"], f["R3"],
            f["R0"]+f["R1"]+f["R2"]+f["R3"],
            f["R0"]+f["R1"]+f["R2"]+f["R3"]+f["extra"])


def score_classification(flags, probabilities):
    if flags.all() or not flags.any():
        return {"auroc":None,"auprc":None,"brier":float(brier_score_loss(flags,probabilities))}
    edges=np.digitize(probabilities,np.linspace(0,1,11)[1:-1])
    ece=0
    for index in range(10):
        chosen=edges==index
        if chosen.any():
            ece+=chosen.mean()*abs(probabilities[chosen].mean()-flags[chosen].mean())
    return {"auroc":float(roc_auc_score(flags,probabilities)),
            "auprc":float(average_precision_score(flags,probabilities)),
            "brier":float(brier_score_loss(flags,probabilities)),"ece":float(ece)}


def fit_nested(x,target,groups):
    outer=GroupKFold(n_splits=5)
    probabilities=np.empty(len(target))
    regression=np.empty(len(target))
    upper=np.empty(len(target))
    binary=target>0
    for train,test in outer.split(x,target,groups):
        inner=GroupKFold(n_splits=4)
        best_loss=np.inf
        best_alpha=1.0
        for alpha in (0.1,1.0,10.0):
            errors=[]
            for fit,val in inner.split(x[train],target[train],groups[train]):
                reg=make_pipeline(StandardScaler(),Ridge(alpha=alpha))
                reg.fit(x[train[fit]],target[train[fit]])
                errors.extend((reg.predict(x[train[val]])-target[train[val]])**2)
            if np.mean(errors)<best_loss:
                best_loss,best_alpha=np.mean(errors),alpha
        clf=(make_pipeline(StandardScaler(),LogisticRegression(C=1.0,max_iter=2000))
             if np.unique(binary[train]).size==2 else DummyClassifier(strategy="prior"))
        clf.fit(x[train],binary[train])
        classes=list(clf.classes_)
        probabilities[test]=clf.predict_proba(x[test])[:,classes.index(True)] if True in classes else 0.
        if np.unique(binary[train]).size==2:
            # Calibrate only from inner source-held-out probabilities.
            calibration= cross_val_predict(
                make_pipeline(StandardScaler(),LogisticRegression(C=1.0,max_iter=2000)),
                x[train],binary[train],groups=groups[train],cv=inner,method="predict_proba")[:,1]
            clip=lambda values: np.clip(values,1e-6,1-1e-6)
            def logit(values):
                p=clip(values)
                return np.log(p/(1-p)).reshape(-1,1)
            platt=LogisticRegression(max_iter=1000).fit(logit(calibration),binary[train])
            probabilities[test]=platt.predict_proba(logit(probabilities[test]))[:,1]
        ridge=make_pipeline(StandardScaler(),Ridge(alpha=best_alpha)).fit(x[train],target[train])
        regression[test]=ridge.predict(x[test])
        quantile=make_pipeline(StandardScaler(),QuantileRegressor(quantile=.9,alpha=.001,solver="highs"))
        upper[test]=quantile.fit(x[train],target[train]).predict(x[test])
    return probabilities,regression,upper


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run",type=Path,required=True)
    opts=parser.parse_args()
    folds=opts.run/"c3e/fold_outputs"
    rows=[]
    for index in range(5):
        path=folds/f"fold_{index}"/"clips.jsonl"
        observations=[json.loads(line) for line in path.read_text(encoding="utf8").splitlines()]
        assert len(observations)==588 and {row["fold"] for row in observations}=={index}
        rows.extend(observations)
    rows.sort(key=lambda row:row["sample_id"])
    assert len({row["sample_id"] for row in rows})==2940
    groups=np.array([r["source_id"] for r in rows])
    assert len(set(groups))==420
    baseline=np.array([r["losses"]["A0"] for r in rows])
    target=np.array([r["losses"]["111"] for r in rows])-baseline
    flags=target>0
    feature_sets=list(zip(*(arm_features(row) for row in rows),strict=True))
    performance={}
    arm_policy={}
    action_names=sorted(rows[0]["losses"])
    action_deltas=np.array([[row["losses"][key]-row["losses"]["A0"] for key in action_names] for row in rows])
    coverage=[]
    estimates=[]
    top=np.argsort(-target,kind="stable")[:int(np.ceil(.05*len(target)))]
    rank_cleanup=[]
    for index,values in enumerate(feature_sets):
        x=np.array(values,dtype=np.float64)
        assert np.isfinite(x).all()
        probabilities,expected,upper=fit_nested(x,target,groups)
        name=f"R{index}"
        result=score_classification(flags,probabilities)
        result["prevalence"]=float(flags.mean())
        correlation=spearmanr(target,expected).statistic
        result["spearman"]=float(correlation) if np.isfinite(correlation) else None
        most=np.argsort(-expected,kind="stable")[:len(top)]
        result["top5_recall"]=float(len(set(most).intersection(top))/len(top))
        result["q90_coverage"]=float((target<=upper).mean())
        performance[name]=result
        for i,row in enumerate(rows):
            estimates.append(dict(sample_id=row["sample_id"],source_id=row["source_id"],feature=name,
                                  harm=target[i],p_harm=probabilities[i],estimated_harm=expected[i],q90=upper[i]))
        order=np.argsort(expected,kind="stable")
        rank_cleanup.append((name,order))
        if len(action_names)>2:
            cv=GroupKFold(n_splits=5)
            deltas=cross_val_predict(make_pipeline(StandardScaler(),Ridge(alpha=1.0)),
                                     x,action_deltas,groups=groups,cv=cv)
            picked=deltas.argmin(axis=1)
            chosen=action_deltas[np.arange(len(rows)),picked]
            arm_policy[name]={"mean_loss":float(baseline.mean()+chosen.mean()),
                              "a0_fraction":float((picked==action_names.index("A0")).mean()),
                              "action_counts":dict(zip(action_names,np.bincount(picked,minlength=len(action_names)).tolist(),strict=True))}
    if arm_policy:
        arm_policy["oracle"]={"mean_loss":float(baseline.mean()+action_deltas.min(axis=1).mean())}
    rank_cleanup.extend((("oracle",np.argsort(target,kind="stable")),
                         ("random",np.random.default_rng(42).permutation(len(target)))))
    unique_sources,source_index=np.unique(groups,return_inverse=True)
    draws=np.random.default_rng(42).multinomial(len(unique_sources),np.full(len(unique_sources),1/len(unique_sources)),size=10_000)
    source_total=draws@np.bincount(source_index)
    r0_sorted=rank_cleanup[0][1]
    for name,order in rank_cleanup:
        for fraction in np.linspace(.1,1.,10):
            selected=order[:round(fraction*len(target))]
            r0_at_coverage=r0_sorted[:len(selected)]
            weights=np.zeros(len(target))
            weights[selected]+=target[selected]
            weights[r0_at_coverage]-=target[r0_at_coverage]
            relative_to_r0=(draws@np.bincount(source_index,weights=weights))/source_total
            coverage.append(dict(feature=name,coverage=len(selected)/len(target),
                            risk=float(np.maximum(target[selected],0).mean()),
                            vs_r0=float(weights.mean()),ci_low=float(np.quantile(relative_to_r0,.025)),
                            ci_high=float(np.quantile(relative_to_r0,.975)),
                            total_loss=float(baseline.mean()+target[selected].sum()/len(target)),
                            wins_retained=float((target[selected]<0).sum()/max(1,(target<0).sum()))))
    destination=opts.run/"c3e"
    write_csv(destination/"oof_predictions.csv",estimates)
    write_csv(destination/"risk_coverage.csv",coverage)
    write_json(destination/"screen.json",dict(scope="registered 5s train crops",clips=2940,sources=420,
                comparison="A0 vs F111",epsilon=0.0,metrics=performance,action_policy=arm_policy,
                warnings=["Full-length validation and same-coverage guard/PQ comparisons are pending."]))
    print("C3e risk screen and coverage table saved",flush=True)


if __name__=="__main__":
    main()
