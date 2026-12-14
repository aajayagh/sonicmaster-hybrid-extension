"""Matched coverage on full Val using only frozen OOF coefficients and X,S at decision time."""
from .worker import *
from .export import float_wave,ZipFile,gates
from .paired import draw_weights,interval,paired
from .summary import panel,guard_table
from scripts.extension.v4_losses import MultiResSTFTLoss
from scripts.extension.v5_c3c_probe import roundtrip
from sklearn.metrics import roc_auc_score,average_precision_score
from threadpoolctl import threadpool_limits
import torch

def select(source,rendered,mask):
    return {k:([b if use else a for a,b,use in zip(source[k],rendered[k],mask,strict=True)]
                 if k=='errors' else np.where(mask[:,None] if k=='emb' else mask,rendered[k],source[k])) for k in source}

def main(part):
    torch.set_num_threads(3)
    assert part in (0, 1)
    rows,ref,a0,_,_=verify()
    ids=[r['sample_id'] for r in rows]
    sources=[r['source_id'] for r in rows]
    frozen=read(single('policy.json'))
    assert ids==frozen['ids']
    assert 0 <= frozen['u_parity'] <= 1e-5 and 0 <= frozen['waveform_max_abs'] <= 2e-6
    assert frozen['fit_sha']==read(Path('fit_lock.json'))['sha256']
    assert frozen['protocol_sha']==sha(Path('protocol_M3.json'))
    keep={a:np.array(x,dtype=bool) for a,x in frozen['keep'].items()}
    assert all(v.shape==(560,) for v in keep.values())
    for name in ('R0','R1'):
        assert keep[name+'_80'].sum()==448
        assert keep[name+'_matched'].sum()==keep['M2'].sum()
    risk=frozen['risk']
    prior=reference()
    old=panel(prior,ids,['input','A0',M0],True)
    if part==0:
        m0=old[M0]
    else:
        gates()
        m0=panel(single('panel0/receipt.json').parent,ids,[M0,c3.LEARNED])[M0]
    # No ground truth has been used to make any choice above.
    mr=MultiResSTFTLoss()
    error=[]
    rec=read(single('parity0.json'))['records']
    with ZipFile(single('float0.zip')) as z,torch.inference_mode():
        for row in rows:
            sid=row['sample_id']
            clean=array(ref/(row['source_id']+'_clean.flac'),N)
            y=float_wave(z,rec,M0,sid)
            output=roundtrip(y.clip(-1,1),'PCM_16' if part==0 else 'PCM_24')
            c=torch.from_numpy(clean.T.copy())[None]
            error.append([mr(torch.from_numpy(v.T.copy())[None],c).item() for v in (array(a0/row['a0_path'],N),output)])
    val={a:select(old['A0'],m0,v) for a,v in keep.items()}
    val.update({M0:m0,'A0':old['A0']})
    es,ey=np.array(error).T
    losses={a:np.where(v,ey,es) for a,v in keep.items()}
    losses.update({M0:ey,'A0':es})
    contrasts=[('R1_matched','M2'),('R1_80','R0_80'),('R1_train',M0),('R1_matched',M0)]
    with np.load(prior/'embeddings.npz',allow_pickle=False) as z:clean=z['clean']
    report=paired(sources,{a:dict(pq=v['pq'],ssim=v['ssim'],kl1000=v['kl1000'],mrstft=losses[a]) for a,v in val.items()},
                  clean,{a:v['emb'] for a,v in val.items()},contrasts)
    w,n,g=draw_weights(sources)
    for a,b in contrasts:
        contrast=report['paired_contrasts'][a+'_minus_'+b]
        contrast['relative_improvement']=interval(1-(w@losses[a])/(w@losses[b]),n,g,False)
    report['guards']=guard_table(rows,{**val,'input':old['input']},['R1_matched','M2','R1_80','R0_80','R1_train'])
    report['kept']={k:int(v.sum()) for k,v in keep.items()}
    report['classification']={a:dict(auroc=float(roc_auc_score(ey>es,v)),auprc=float(average_precision_score(ey>es,v))) for a,v in risk.items()}
    report['policy_sha256']=sha(single('policy.json'))
    report['cohort']='Val development 560'
    report['encoding']='PCM16' if part==0 else 'PCM24'
    save(OUT/'result.json',report)
if __name__=='__main__':
    with threadpool_limits(1):main(int(sys.argv[1]))
