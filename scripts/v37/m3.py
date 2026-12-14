"""Matched coverage on full Val using only frozen OOF coefficients and X,S at decision time."""
from .worker import *
from .export import float_wave,ZipFile,gates
from .paired import draw_weights,interval,paired
from .summary import panel,guard_table
from scripts.extension import v5_core as core
from scripts.extension.v4_models import compute_track_norm,lr_to_ms,stft_ms
from scripts.extension.v4_losses import MultiResSTFTLoss
from scripts.extension.v5_c3c_probe import roundtrip
from scipy.special import expit
from sklearn.metrics import roc_auc_score,average_precision_score
from threadpoolctl import threadpool_limits
import torch

@torch.inference_mode()
def signals(x,s,model):
    inx,ins,_,stats=compute_track_norm(*[torch.from_numpy(w)[None] for w in [x,s]])
    width=8*44100
    hop=width//2
    xp,sp=[torch.nn.functional.pad(w,(hop,hop),mode='reflect') for w in (inx,ins)]
    starts=list(range(0,N+1,hop))
    if starts[-1]<N:starts.append(N)
    output=[]
    for i in starts:
        a,b=xp[:,:,i:i+width],sp[:,:,i:i+width]
        za,zb=(stft_ms(lr_to_ms(w)) for w in [a,b])
        feats=core.extract_standalone_blind_features(a,b,za,zb,rms_x_raw=stats[:,0].float().exp())
        loc=core.upsample_gate_to_stft(torch.sigmoid(model.utility_net(feats)),n_frames=za.shape[-1],band_map_4=model.band_map_4)
        eff=((loc-model.u_deadzone_lo)/(model.u_deadzone_hi-model.u_deadzone_lo)).clamp(0,1)
        output.append([loc.mean().item(),eff.mean().item(),*model.utility_net.in_norm(feats).mean((0,1,2)).tolist()])
    return np.mean(output,axis=0)

def routes(rows,ref,a0,checks,records):
    saved=torch.load(checks[c3.LEARNED],map_location='cpu',weights_only=True)
    model=core.V5BlindRouteNet(**{k:saved['inference_config'][k] for k in ('hop','gate_bias_init','fixed_gamma_one','u_deadzone_lo','u_deadzone_hi')})
    model.load_state_dict(saved['model'],strict=True)
    model.eval()
    coefs=read(single('linear.json'))['arms']
    feats=[]
    for i,row in enumerate(rows):
        sid=row['sample_id']
        x,s=read_pair(ref/(sid+'_input.flac'),a0/row['a0_path'],row['input_sha256'],row['a0_sha256'])
        feats.append(signals(x,s,model))
        if i%40==0:print('M3 features',i+1,flush=True)
    features=np.array(feats)
    assert features.shape==(560,30) and np.isfinite(features).all()
    expected=np.array([records[r['sample_id']][M0]['u'] for r in rows])
    parity=float(np.max(abs(expected-features[:,1])))
    assert parity<=1e-5, parity
    keep={'M2':expected<.5}
    risk={}
    for name,raw in [('R0',features[:,:2]),('R1',features[:,2:])]:
        coef=coefs[name]
        v=(raw-np.array(coef['mean']))/np.array(coef['scale'])
        pred=v@np.array(coef['coef'])+coef['intercept']
        risk[name]=expit(v@np.array(coef['log_coef'])+coef['log_bias'])
        ranked=np.argsort(pred,kind='stable')
        for suffix,k in [('_80',448),('_matched',int(keep['M2'].sum()))]:
            keep[name+suffix]=np.isin(np.arange(560),ranked[:k])
        keep[name+'_train']=pred<=coef['score80']
    return keep,risk,parity

def select(source,rendered,mask):
    return {k:([b if use else a for a,b,use in zip(source[k],rendered[k],mask,strict=True)]
                 if k=='errors' else np.where(mask[:,None] if k=='emb' else mask,rendered[k],source[k])) for k in source}

def main(part):
    torch.set_num_threads(3)
    rows,ref,a0,_,checks=verify()
    ids=[r['sample_id'] for r in rows]
    sources=[r['source_id'] for r in rows]
    prior=reference()
    old=panel(prior,ids,['input','A0',M0],True)
    if part==0:
        keep,risk,parity=routes(rows,ref,a0,checks,read(single('parity0.json'))['records'])
        save(OUT/'policy.json',dict(ids=ids,u_parity=parity,keep={k:v.tolist() for k,v in keep.items()},
                                   risk={k:v.tolist() for k,v in risk.items()},fit_sha=sha(single('linear.json'))))
        m0=old[M0]
    else:
        gates()
        frozen=read(single('policy.json'))
        assert ids==frozen['ids']
        keep={a:np.array(x,dtype=bool) for a,x in frozen['keep'].items()}
        risk=frozen['risk']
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
    report['cohort']='Val development 560'
    report['encoding']='PCM16' if part==0 else 'PCM24'
    save(OUT/'result.json',report)
if __name__=='__main__':
    with threadpool_limits(1):main(int(sys.argv[1]))
