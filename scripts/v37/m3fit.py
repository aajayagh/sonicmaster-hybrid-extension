"""Refit the preregistered linear OOF screens on Kaggle CPU after the cheap screen."""
import json,struct
from pathlib import Path
import numpy as np
from sklearn.linear_model import LogisticRegression,Ridge
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits
def main():
    rows=json.loads(Path('ids.json').read_bytes())
    d=np.asarray(list(struct.iter_unpack('<dd33f',Path('data.bin').read_bytes())))
    assert d.shape==(2940,35) and np.isfinite(d).all()
    assert len({s for s,i in rows})==2940 and len({s.split('_')[0] for s,i in rows})==420
    y=d[:,1]-d[:,0]
    out={'train_sources':420,'train_clips':2940,'cohort':'OOF training only','arms':{}}
    for name,x in [('R0',d[:,2:4]),('R1',d[:,4:32])]:
        scale=StandardScaler().fit(x)
        xs=scale.transform(x)
        classifier=LogisticRegression(C=1,max_iter=2000).fit(xs,y>0)
        model=Ridge(alpha=1).fit(xs,y)
        out['arms'][name]=dict(mean=scale.mean_.tolist(),scale=scale.scale_.tolist(),coef=model.coef_.tolist(),
          intercept=float(model.intercept_),score80=float(np.quantile(model.predict(xs),.8)),
          log_coef=classifier.coef_[0].tolist(),log_bias=float(classifier.intercept_[0]))
    Path('/kaggle/working/linear.json').write_text(json.dumps(out,indent=2,allow_nan=False))
if __name__=='__main__':
    with threadpool_limits(1):main()
