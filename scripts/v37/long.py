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
    width=1024
    offset=44100//4
    delta=np.max(np.abs(np.diff(w,axis=0)),axis=1)
    joins=list(range(period*44100,len(w)-width+1,period*44100))
    if period==4 and len(w)%(period*44100):
        joins=sorted(set(joins+[len(w)-period*44100]))
    win=np.hanning(width)[:,None]
    def measures(j):
        left,right=w[j-width:j],w[j:j+width]
        energy=abs(10*np.log10((np.mean(left**2)+1e-12)/(np.mean(right**2)+1e-12)))
        a,b=(np.fft.rfft(v*win,axis=0) for v in (left,right))
        cross=a*b.conj()
        norm=abs(cross).sum()
        return float(energy),float(1-cross.real.sum()/norm) if norm>0 else None
    center=[measures(j) for j in joins]
    nearby=[measures(j+t) for j in joins for t in (-offset,offset) if width<=j+t<=len(w)-width]
    def describe(rows):
        out={}
        for idx,key in enumerate(('abs_energy_db','phase_distance')):
            values=[r[idx] for r in rows if r[idx] is not None]
            out[key]=dict(n=len(values),undefined=len(rows)-len(values),
                          median=float(np.median(values)) if values else None,
                          p95=float(np.quantile(values,.95)) if values else None)
        return out
    return dict(n=len(joins),max_center=float(delta[np.asarray(joins)-1].max()),typical_p99=float(np.quantile(delta,.99)),
        peak_10ms=float(max(delta[i-441:i+441].max() for i in joins)),at_join=describe(center),nearby=describe(nearby))


def with_gate_trace(net,xt,st):
    forward=net.forward_normalized
    chunks=[]
    def record(*args,**kwargs):
        y,d=forward(*args,**kwargs)
        chunks.append(d['u_eff_mean'].detach())
        return y,d
    net.forward_normalized=record
    try:
        z,diag=net.forward_track(xt,st)
    finally:
        net.forward_normalized=forward
    values=torch.stack(chunks).cpu().tolist()
    assert values and all(0<=v<=1 for v in values)
    return z,diag,values

def main():
    from scripts.extension.branch_r import estimate_lag_samples
    dev_infer.setup()
    lock=candidate()
    model,base,assets=models(lock)
    del base,assets  # The shared loader also returns a control that this study does not use.
    teacher=inference.load_teacher()
    source=single('maestro/manifest.json')
    protocol=read(Path('protocol_long.json'))
    build=read(Path('build.json'))
    assert build['pinned_inputs']['long_protocol']==sha(Path('protocol_long.json'))
    assert sha(source)==protocol['manifest_sha256'] and build['candidate']==sha(Path('candidate.json'))
    supplement=Path('protocol_long_timing.json')
    assert sha(supplement)==build['pinned_inputs']['long_timing']
    timing=read(supplement)
    assert timing['candidate']==build['candidate'] and timing['protocol']==sha(Path('protocol_long.json'))
    assert timing['sample_rate']==44100 and timing['max_lag_samples']==512
    assert all(sha(Path(name))==digest for name,digest in build['files'].items())
    records=[]
    for row in read(source)['rows']:
        if 'long_sha256' not in row:continue
        f=source.parent/(row['source_id']+'_full.flac')
        assert sha(f)==row['long_sha256']==protocol['long_sha256'][row['source_id']]
        audio=array(f)
        x=sosfilt(butter(3,4000,fs=44100,output='sos'),audio,axis=0).astype('float32')
        assert len(x)==row['long_frames']
        torch.cuda.reset_peak_memory_stats()
        resident=torch.cuda.memory_allocated()
        start=stamp()
        s=teacher_long(teacher,x)
        lap=stamp()
        tmp=TMP/(row['source_id']+'_A0.flac')
        write_audio(tmp,s)
        s=array(tmp)
        ready=stamp()
        aligned=align_teacher_to_input(x.T.copy(),s.T.copy(),max_lag=512).copy()
        xt,st=(torch.from_numpy(v)[None].cuda() for v in [x.T.copy(),aligned])
        with torch.inference_mode():
            z,diag,chunks=with_gate_trace(model,xt,st)
            y=envelope(z[0].T.cpu().numpy(),aligned.T,lock['kappa'])
        rendered=stamp()
        output=TMP/(row['source_id']+'_candidate.flac')
        sf.write(output,np.clip(y,-1,1),44100,format='FLAC',subtype='PCM_24')
        y=array(output)
        stop=stamp()
        peak=torch.cuda.max_memory_allocated()
        assert s.shape==y.shape==x.shape and np.isfinite(y).all()
        # These offsets are observational only. The exported data are never shifted again.
        lags={}
        for name, signal in [('A0',s),('candidate',y)]:
            lag,_=estimate_lag_samples(x,signal,max_lag=timing['max_lag_samples'])
            lags[name]={'samples':lag,'at_limit':abs(lag)==timing['max_lag_samples']}
        n=len(x)/44100
        records.append(dict(id=row['source_id'],duration=n,seconds=stop-start,a0_seconds=lap-start,v5_including_io=stop-lap,
            pcm16_io_seconds=ready-lap,v5_compute_seconds=rendered-ready,pcm24_io_seconds=stop-rendered,
            frames=len(x),lag=lags,resident_bytes=resident,vram_bytes=peak,rtf=(stop-start)/n,v5_rtf=(stop-lap)/n,
            u_eff=diag['u_eff_mean'],u_chunks=chunks,sha256=sha(output),
            input_4s=boundary(x,4),teacher_4s=boundary(s,4),input_20s=boundary(x,20),output_4s=boundary(y,4),teacher_20s=boundary(s,20),output_20s=boundary(y,20)))
        del z,xt,st
        print('Full songs',len(records),flush=True)
    assert len(records)==10 and {r['id'] for r in records}==set(protocol['long_sha256'])
    save(OUT/'result.json',dict(rows=records,candidate=lock,build=build,device=torch.cuda.get_device_name(),
                                torch_version=str(torch.__version__)))
if __name__=='__main__':main()
