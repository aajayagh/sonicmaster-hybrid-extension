"""Kaggle CPU validation of release inputs, packaging, export maths and the decision function."""
from scripts.v37.worker import *
from scripts.v37.export import envelope
from scripts.v37.summary import frontier,panel,guard_table
from scripts.extension.v5_c3c_probe import roundtrip
from scripts.extension.v5_core import LocalUtilityComplexLoss
import torch
def main():
    ver=install()
    rows=c3.validation_rows()
    ids=[r['sample_id'] for r in rows]
    d=reference()
    orig=read(d/'summary.json')
    values=panel(d,ids,c3.ARMS,True)
    table=guard_table(rows,values,c3.ARMS[2:])
    for name,item in table.items():
        for key,stat in item['attributes'].items():
            assert abs(stat['guard']-orig['guards'][name]['attributes'][key]['normalized_vs_A0'])<1e-8
    scores=orig['groups']['all']['systems']
    winner,passed=c3.select_candidate(scores,{a:s['violations'] for a,s in table.items()})
    assert winner is None and passed==orig['decision']['gates']
    assert frontier([(1,1),(1,2),(2,1),(3,.5),(.5,1)])==[(1,2),(2,1),(3,.5)]
    path=single('verified.json')
    assert read(path)==P['release']
    for m in P['release']['checkpoints']:assert sha(path.parent/m['path'])==m['sha256']
    for k,v in P['scorers'].items():assert sha(single('v36_scorers.json').parent/k)==v
    torch.manual_seed(42)
    rng=np.random.default_rng(42)
    x=rng.normal(size=(44100,2)).astype('float32')*.08
    s=rng.normal(size=x.shape).astype('float32')*.07
    assert np.array_equal(envelope(x,s,0),x)
    same=float(np.max(np.abs(x-envelope(x,x,1))))
    assert same<=1e-6
    for k in (.5,1):
        y=envelope(x,s,k)
        assert y.shape==s.shape and np.isfinite(y).all()
        assert abs(np.sqrt((y*y).mean())-np.sqrt((s*s).mean()))<1e-6
    weights=torch.rand(4,1,1025,87)
    expanded=(1-.8*weights).clamp(0,1).expand(-1,2,-1,-1)
    uniform=expanded.mean((1,2,3),keepdim=True)
    delta=float((uniform.expand_as(expanded).mean((1,2,3))-expanded.mean((1,2,3))).abs().max())
    assert delta<1e-6
    save(OUT/'audit.json',dict(versions=ver,guard_matches=60,original_selected=winner,synthetic_env_identity_max=same,
         synthetic_uniform_mean_max_error=delta,control='synthetic audio; no PCM24 candidate scoring',build=read(Path('build.json'))))
if __name__=='__main__':main()
