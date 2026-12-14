"""Ten full recordings. Assess audio boundaries and both wall times after selection."""
from .confirm import *
from scripts.v36 import dev_infer,inference
from scipy.signal import butter,sosfilt
def stamp():
    torch.cuda.synchronize()
    return time.monotonic()
@torch.inference_mode()
def teacher_long(teacher,x):
    model,vae=teacher
    parts=[]
    previous=None
    overlap=10*44100
    for start in range(0,len(x),20*44100):
        clip=x[start:start+30*44100]
        samples=torch.from_numpy(clip.T.copy())[None].cuda()
        samples=torch.nn.functional.pad(samples,(0,30*44100-len(clip)))
        z=vae.encode(samples).latent_dist.mode()
        out=model.inference_flow(z.transpose(1,2),inference.BLIND,audiocond_latents=previous,
               num_inference_steps=10,timesteps=None,guidance_scale=1.,duration=30,seed=0,disable_progress=True,
               num_samples_per_prompt=1,callback_on_step_end=None,solver='Euler')
        wave=vae.decode(out.transpose(2,1)).sample
        previous=vae.encode(wave[:,:,-overlap:]).latent_dist.mode().transpose(1,2)
        parts.append(wave[0].T.cpu().numpy())
    # Anchor starts on the source timeline. Avoid accumulating the VAE truncation.
    a=np.zeros_like(x)
    h=np.zeros((len(x),1),dtype='float32')
    for i,y in enumerate(parts):
        start=20*44100*i
        y=y[:len(x)-start]
        w=np.ones((len(y),1),dtype='float32')
        ov=N-20*44100
        if i:w[:min(len(w),ov),0]=np.linspace(0,1,ov)[:len(w)]
        if i+1<len(parts) and len(w)>20*44100:w[20*44100:,0]=np.linspace(1,0,ov)[:len(w)-20*44100]
        a[start:start+len(y)]+=w*y
        h[start:start+len(y)]+=w
    assert np.all(h>0)
    return (a/h).clip(-1,1)
def boundary(w,period):
    delta=np.max(np.abs(np.diff(w,axis=0)),axis=1)
    joins=np.arange(period*44100,len(w)-1024,period*44100)
    return dict(n=len(joins),max_center=float(delta[joins-1].max()),typical_p99=float(np.quantile(delta,.99)),
        peak_10ms=float(max(delta[i-441:i+441].max() for i in joins)))
def main():
    dev_infer.setup()
    lock=candidate()
    model,base,assets=models(lock)
    teacher=inference.load_teacher()
    source=single('maestro/manifest.json')
    records=[]
    for row in read(source)['rows']:
        if 'long_sha256' not in row:continue
        f=source.parent/(row['source_id']+'_full.flac')
        assert sha(f)==row['long_sha256']
        audio=array(f)
        x=sosfilt(butter(3,4000,fs=44100,output='sos'),audio,axis=0).astype('float32')
        torch.cuda.reset_peak_memory_stats()
        start=stamp()
        s=teacher_long(teacher,x)
        lap=stamp()
        tmp=OUT/(row['source_id']+'_A0.flac')
        write_audio(tmp,s)
        s=array(tmp)
        aligned=align_teacher_to_input(x.T.copy(),s.T.copy(),max_lag=512).copy()
        xt,st=(torch.from_numpy(v)[None].cuda() for v in [x.T.copy(),aligned])
        with torch.inference_mode():
            z,diag=model.forward_track(xt,st)
            y=envelope(z[0].T.cpu().numpy(),aligned.T,lock['kappa'])
        stop=stamp()
        assert y.shape==x.shape and np.isfinite(y).all()
        n=len(x)/44100
        records.append(dict(id=row['source_id'],duration=n,seconds=stop-start,a0_seconds=lap-start,v5_including_io=stop-lap,
            rtf=(stop-start)/n,v5_rtf=(stop-lap)/n,vram_bytes=torch.cuda.max_memory_allocated(),u_eff=diag['u_eff_mean'],
            input_4s=boundary(x,4),output_4s=boundary(y,4),teacher_20s=boundary(s,20),output_20s=boundary(y,20)))
        print('Full songs',len(records),flush=True)
    assert len(records)==10
    save(OUT/'result.json',dict(rows=records,candidate=lock,build=read(Path('build.json'))))
if __name__=='__main__':main()
