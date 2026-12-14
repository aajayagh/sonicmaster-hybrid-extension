"""Cheap OOF screen on five source-disjoint 5 s crop folds."""
from pathlib import Path
import csv,io,json,struct,hashlib
import numpy as np
from scipy.stats import spearmanr
from sklearn.linear_model import LogisticRegression,Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score,average_precision_score,brier_score_loss
from threadpoolctl import threadpool_limits
from scripts.extension.v5_c3c_harm import write_csv,write_json
from scripts.v37.paired import draw_weights,interval
OUT=Path('/kaggle/working')
def main():
    rows=json.loads(Path('ids.json').read_bytes())
    contract=json.loads(Path('diagnostics.json').read_bytes())['c3e']
    assert len(rows)==len({s for s,k in rows})==2940
    src=np.array([sid.split('_')[0] for sid,k in rows])
    folds=np.array([k for sid,k in rows])
    assert len(set(src))==420
    for k in range(5):
        assert len(set(src[folds==k]))==84 and not set(src[folds==k])&set(src[folds!=k])
    y=np.asarray(list(struct.iter_unpack('<dd33f',Path('data.bin').read_bytes())))
    assert y.shape==(2940,35) and np.isfinite(y).all()
    harm=y[:,1]-y[:,0]
    flags=(harm>0).astype(int)
    result={'sources':420,'clips':2940,'seconds_per_crop':5,'arms':{},'prevalence':float(flags.mean())}
    ranks={}
    for arm,features in zip(('R0','R1','R2'),(y[:,2:4],y[:,4:32],y[:,32:35]),strict=True):
        prob=np.zeros(len(rows));pred=np.zeros(len(rows))
        for k in range(5):
            test=folds==k;train=~test
            log=make_pipeline(StandardScaler(),LogisticRegression(C=1,max_iter=2000))
            reg=make_pipeline(StandardScaler(),Ridge(alpha=1.))
            prob[test]=log.fit(features[train],flags[train]).predict_proba(features[test])[:,1]
            pred[test]=reg.fit(features[train],harm[train]).predict(features[test])
        top=round(.05*len(rows))
        bins=np.minimum((prob*10).astype(int),9)
        ece=sum(np.mean(bins==j)*abs(prob[bins==j].mean()-flags[bins==j].mean()) for j in set(bins))
        result['arms'][arm]=dict(auroc=float(roc_auc_score(flags,prob)),auprc=float(average_precision_score(flags,prob)),
            brier=float(brier_score_loss(flags,prob)),ece=float(ece),spearman=float(spearmanr(pred,harm).statistic),
            top5_recall=len(set(np.argsort(-pred)[:top])&set(np.argsort(-harm)[:top]))/top)
        ranks[arm]=np.argsort(pred,kind='stable')
    ranks.update(oracle=np.argsort(harm,kind='stable'),random=np.random.default_rng(42).permutation(len(rows)))
    weights,n,g=draw_weights(src)
    denom=weights.sum(1)
    table=[]
    for c in contract['coverages']:
        keep=round(len(rows)*c)
        def policy(a):
            z=np.zeros(len(rows))
            z[ranks[a][:keep]]=harm[ranks[a][:keep]]
            return z
        base=policy('R0')
        for a in ranks:
            z=policy(a)
            delta=interval((weights@(z-base))/denom,n,g,False)
            better_wins=np.minimum(z,0).sum()<=np.minimum(base,0).sum()
            table.append(dict(arm=a,coverage=c,keep=keep,loss=float((y[:,0]+z).mean()),delta=delta['estimate'],
                low=delta['ci95'][0],high=delta['ci95'][1],wins_preserved=bool(better_wins)))
    result['eligible_for_full_length_check']=[r['arm'] for r in table if r['arm'] in ['R1','R2'] and r['coverage']==contract['primary_coverage'] and r['high']<0 and r['wins_preserved']]
    write_csv(OUT/'risk_coverage.csv',table)
    write_json(OUT/'risk.json',result)
if __name__=='__main__':
    with threadpool_limits(1):main()
