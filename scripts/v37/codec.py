"""C3d.6: preserve the V36 A0 operation order and capture pre-clamp tensors on Kaggle."""
from scripts.v37.worker import *
from scripts.v36 import inference as inf,dev_infer
from scripts.extension.v4_losses import MultiResSTFTLoss
from scripts.extension.v5_c3c_probe import roundtrip
import torch,io

def pair(teacher,x,prompt):
    model,vae=teacher
    raw=torch.tensor(x.T,dtype=torch.float32,device=model.transformer.device)[None]
    z=vae.encode(raw).latent_dist.mode()
    out=model.inference_flow(z.transpose(1,2),prompt,audiocond_latents=None,num_inference_steps=10,
        timesteps=None,guidance_scale=1.,duration=30,seed=0,disable_progress=True,num_samples_per_prompt=1,
        callback_on_step_end=None,solver='Euler')
    sf32=vae.decode(out.transpose(2,1)).sample[0].cpu().numpy().T
    n=vae.decode(z).sample[0].cpu().numpy().T
    return sf32,n
def main():
    from scripts.extension.branch_r import estimate_lag_samples
    start=time.monotonic()
    dev_infer.setup()
    if Path('pool.json').is_file() and read(Path('build.json')).get('stage')=='codec':
        # The codec contrast uses only original X, clean, A0 and the independently pinned V36 teacher.
        # No V5 model, learned weights, crop set or perceptual scorer enters this experiment.
        from .pool_mount import validate_rows
        assert sha(Path(c3.VAL)/'c3b_registered.json')==read(Path('build.json'))['registry']
        rows=c3.validation_rows()
        ref,a0=validate_rows(rows,read(Path('original_refs.json'))['files'])
    else:
        rows,ref,a0,_,_=verify()
    policy=read(Path('diagnostics.json'))['codec']
    ids=policy['ids']
    meta={r['sample_id']:r for r in rows}
    index={r['sample_id']:r for r in read(Path(c3.VAL)/'c3b_registered.json')['gt_a0_manifest.csv']['rows']}
    teacher=inf.load_teacher()
    loss=MultiResSTFTLoss().cuda()
    trace={}
    def case(sid):
        r=meta[sid]
        xfile=ref/(sid+'_input.flac')
        assert sha(xfile)==r['input_sha256']
        x=array(xfile)
        assert x.shape==(1323000,2)
        x=roundtrip(x,'PCM_16')
        sp=a0/r['a0_path']
        assert sha(sp)==r['a0_sha256']
        s,n=pair(teacher,x,index[sid]['prompt'])
        assert n.shape==s.shape==(N,2)
        s16=roundtrip(s.clip(-1,1),'PCM_16')
        a=array(sp,N)
        t=x[:N]+(s-n)
        delta=(s-x[:N])-((n-x[:N])+(s-n))
        peak=float(abs(delta).max())
        assert np.isfinite([s,n,t]).all()
        result=dict(sample_id=sid,source_id=r['source_id'],n=N,identity_max_abs=peak,
            exact=bool(np.array_equal(s16,a)),pcm_delta=float(abs(s16-a).max()))
        for tag,v in [('N',n),('S',s),('T',t)]:
            result[tag+'_peak']=float(abs(v).max())
            result[tag+'_lag']=int(estimate_lag_samples(x[:N],v,max_lag=512)[0])
            z=torch.stft(torch.from_numpy(v.mean(1)).cuda(),2048,512,window=torch.hann_window(2048,device='cuda'),return_complex=True)
            zx=torch.stft(torch.from_numpy(x[:N].mean(1)).cuda(),2048,512,window=torch.hann_window(2048,device='cuda'),return_complex=True)
            result[tag+'_phase_cosine']=float((zx*z.conj()).real.sum()/(zx.abs()*z.abs()).sum().clamp_min(1e-12))
        if result['exact'] and peak<=policy['identity_tol']:
            clean=torch.from_numpy(array(ref/(r['source_id']+'_clean.flac'),N).T.copy())[None].cuda()
            for name,v in [('X',x[:N]),('S',s16),('T',roundtrip(t.clip(-1,1),'PCM_16'))]:
                result[name+'_mrstft']=loss(torch.from_numpy(v.T.copy())[None].cuda(),clean).item()
        return result
    with torch.inference_mode():
        for sid in ids:trace[sid]=case(sid)
        ok=all(r['exact'] and r['identity_max_abs']<=policy['identity_tol'] for r in trace.values())
        save(OUT/'codec_parity.json',dict(passed=ok,cases=trace,policy=policy,build=read(Path('build.json'))))
        if not ok:return
        for sid in sorted(meta):
            if sid not in trace:trace[sid]=case(sid)
            if not trace[sid]['exact'] or trace[sid]['identity_max_abs']>policy['identity_tol']:
                save(OUT/'failed_parity.json',trace[sid]);return
            if len(trace)%40==0:print('codec',len(trace),flush=True)
    from scripts.v37.paired import draw_weights
    from scripts.extension.v5_c3c_harm import write_csv
    write_csv(OUT/'codec.csv',list(trace.values()))
    out={}
    for name,group in [('all',list(trace.values())),('a0_win',[r for r in trace.values() if r['S_mrstft']<r['X_mrstft']])]:
        w,n,g=draw_weights([r['source_id'] for r in group])
        s=w@np.array([r['S_mrstft'] for r in group])
        t=w@np.array([r['T_mrstft'] for r in group])
        d=1-t/s
        out[name]=dict(clips=len(group),sources=n,reduction=d[0],ci95=np.quantile(d[1:10001],[.025,.975]).tolist())
    save(OUT/'result.json',dict(groups=out,seconds=time.monotonic()-start))
if __name__=='__main__':main()
