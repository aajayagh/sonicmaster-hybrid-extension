"""Kaggle CPU only. Fit source-crossed tail-risk rules without an evaluator or any validation labels."""
import time

import numpy as np
from sklearn import __version__ as sklearn_version
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from .method10 import load, save, sha, OUTPUT, predict_serialized, predict


def serialize(model):
    trees=[]
    for item in model.estimators_[:,0]:
        tree=item.tree_
        trees.append(dict(left=tree.children_left.tolist(),right=tree.children_right.tolist(),
                          feature=tree.feature.tolist(),threshold=tree.threshold.tolist(),
                          value=tree.value.ravel().tolist()))
    return dict(init=float(model.init_.constant_.ravel()[0]),rate=float(model.learning_rate),trees=trees)


def cross_features(raw, target, folds):
    result=np.full((len(target),3),np.nan)
    result[:,0]=raw[:,1]
    for k in range(5):
        j=folds==k
        assert j.sum()==588
        for i,x in enumerate([raw[:,:2],raw[:,2:]],1):
            scaler=StandardScaler().fit(x[~j])
            classifier=LogisticRegression(C=1.,max_iter=2000,random_state=42)
            classifier.fit(scaler.transform(x[~j]),target[~j]>0)
            assert classifier.n_iter_.max()<2000
            result[j,i]=classifier.predict_proba(scaler.transform(x[j]))[:,1]
    assert np.isfinite(result).all() and (result>=0).all() and (result<=1).all()
    return result


def main():
    started=time.monotonic()
    build,spec=load('lock10.json'),load('spec10.json')
    assert spec['run_id']=='r10' and build['protocol']==sha('spec10.json')
    assert all(sha(k)==v for k,v in build['files'].items())
    assert set(build['files'])=={'ids.json','data.bin','inference.json','spec10.json','scripts/v38/fit10.py',
                                  'scripts/v38/method10.py'}
    assert sha('ids.json')==spec['fit']['ids_sha'] and sha('data.bin')==spec['fit']['data_sha']
    train_ids=load('ids.json')
    source=np.array([z[0].rsplit('_',1)[0] for z in train_ids])
    folds=np.asarray([z[1] for z in train_ids])
    assert len(set(source))==420 and len(train_ids)==2940 and len({z[0] for z in train_ids})==2940
    assert set(folds)==set(range(5)) and all(len(set(folds[source==s]))==1 for s in set(source))
    data=np.fromfile('data.bin',dtype=[('teacher','<f8'),('hybrid','<f8'),('features','<f4',33)])
    assert len(data)==2940
    target=data['hybrid']-data['teacher']
    raw=data['features'][:,:30].astype(float)
    assert np.isfinite(target).all() and np.isfinite(raw).all()
    train=cross_features(raw,target,folds)
    params=spec['fit']['trees']
    meta={}
    models={}
    cuts={}
    for tag,loss in [('q','quantile'),('a','squared_error')]:
        model=GradientBoostingRegressor(loss=loss,**params).fit(train,target)
        models[tag]=model
        meta[tag]=serialize(model)
        prediction=model.predict(train)
        cuts[tag]=np.quantile(prediction,np.asarray(spec['coverages'])/100).tolist()
    cuts['l']=np.quantile(train[:,2],np.asarray(spec['coverages'])/100).tolist()
    # Open observed validation cues only after the training parameters and thresholds are fixed.
    inference=load('inference.json')
    assert set(inference)=={'ids','u','p0','p1','legacy'}
    ids=inference['ids']
    assert len(set(ids))==len(ids)==560
    sources={s.rsplit('_',1)[0] for s in ids}
    assert len(sources)==80 and not sources.intersection(source)
    x=np.column_stack([inference[k] for k in ('u','p0','p1')])
    assert x.shape==(560,3) and np.isfinite(x).all() and (x>=0).all() and (x<=1).all()
    scores={name:m.predict(x) for name,m in models.items()}
    drift={key:float(np.max(abs(scores[key]-predict_serialized(meta[key],x)))) for key in meta}
    assert max(drift.values())<1e-10
    routes=predict(x,dict(models=meta,thresholds=cuts),spec)
    for tag in ['R0_train','R1_train','R1_matched']:
        keep=inference['legacy'][tag]
        assert len(keep)==560 and all(type(v) is bool for v in keep)
        for k in (0,5):
            routes[tag+f'_k{k}']=[keep,'M0' if k==0 else 'k05']
    assert set(routes)==set(spec['alternatives']+spec['ablation'])
    save('routes.json',dict(ids=ids,routes=routes))
    save('models.json',dict(models=meta,thresholds=cuts,training=spec['fit'],drift=drift,
                            sklearn=sklearn_version,numpy=np.__version__))
    save('proof.json',dict(protocol=build['protocol'],build=sha('lock10.json'),index=None,role='fit',
         sources=420,clips=2940,held_sources=80,validation_clips=560,overlap=0,folds=5,
         sklearn=sklearn_version,numpy=np.__version__,drift=drift,
         models=sha(OUTPUT/'models.json'),payload=sha(OUTPUT/'routes.json'),elapsed=time.monotonic()-started))


if __name__=='__main__':
    with threadpool_limits(1):
        main()
