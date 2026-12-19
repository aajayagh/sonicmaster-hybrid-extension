"""TRACE-A feasibility oracles. All GT-dependent choices are diagnostic only."""
import math
import numpy as np
from scipy import signal, ndimage
import torch
import torch.nn.functional as F
from trace_policy import SR,EPS,RAW,POOL,ORACLES,METHODS,POLICY

def power(x):return float(np.mean(np.square(x,dtype=np.float64)))
def nmse(y,g):return power(y-g)/max(power(g),EPS)
def checked(y,x):
    y=np.ascontiguousarray(y,dtype=np.float32)
    if y.shape!=x.shape or not np.isfinite(y).all():raise RuntimeError('Invalid waveform')
    return y

def change(y,x):return power(y-x)/max(power(x),EPS)
def eligible_change(y,x):return not np.array_equal(y,x) and change(y,x)>POLICY['effective_change_min']

def simplex(v):
    u=np.sort(v)[::-1]; css=np.cumsum(u)-1.; k=np.where(u-css/np.arange(1,len(u)+1)>0)[0][-1];return np.maximum(v-css[k]/(k+1),0.)

def convex_oracle(t,g):
    # Global nonnegative sum-to-one weights. Optimize actual waveform squared error.
    q=t.flatten(1); target=g.flatten(); n=q.shape[-1]
    gram=(q@q.T/n).double().cpu().numpy(); b=(q@target/n).double().cpu().numpy()
    gram=(gram+gram.T)*.5; L=max(float(np.linalg.eigvalsh(gram)[-1]),EPS)
    best=int(np.argmin(np.diag(gram)-2*b)); w=np.eye(len(t))[best]; z=w.copy(); a=1.
    for _ in range(POLICY['convex_iterations']):
        v=simplex(z-(gram@z-b)/L); an=(1+math.sqrt(1+4*a*a))/2;z=v+(a-1)/an*(v-w);w=v;a=an
    if w@gram@w-2*w@b>gram[best,best]-2*b[best]+1e-9:w=np.eye(len(t))[best]
    return torch.einsum('k,kcn->cn',torch.as_tensor(w,dtype=t.dtype,device=t.device),t),w.tolist()

def time_oracle(t,g):
    b=POLICY['time_wave_block']; n=g.shape[-1]; pad=(-n)%b
    e=F.pad((t-g).square().mean(1),(0,pad)).reshape(len(t),-1,b).sum(-1)
    ids=e.argmin(0); w=F.one_hot(ids,len(t)).T[None].float();w=F.interpolate(w,size=n,mode='linear',align_corners=False)[0]
    return (t*w[:,None,:]).sum(0),ids.cpu().tolist()

def tf_oracle(t,g):
    nfft=POLICY['n_fft'];hop=POLICY['hop'];win=torch.hann_window(nfft,device=g.device)
    def st(x):return torch.stft(x,nfft,hop,window=win,return_complex=True)
    ref=st(g); cost=[]; bs=(POLICY['freq_block_bins'],POLICY['time_block_frames'])
    # Stream transforms to limit VRAM. One shared mask for L/R; complex STFT, not magnitude substitution.
    for y in t:
        err=(st(y)-ref).abs().square().mean(0)
        cost.append(F.avg_pool2d(err[None,None],bs,bs,ceil_mode=True,count_include_pad=False)[0,0])
    ids=torch.stack(cost).argmin(0); coarse=F.one_hot(ids,len(t)).permute(2,0,1)[None].float()
    weights=F.interpolate(coarse,size=ref.shape[-2:],mode='bilinear',align_corners=False)[0]
    mix=torch.zeros_like(ref)
    for i,y in enumerate(t):
        if bool((weights[i]>0).any()):mix+=st(y)*weights[i][None]
    out=torch.istft(mix,nfft,hop,window=win,length=g.shape[-1]); consistency=float((st(out)-mix).abs().square().sum()/mix.abs().square().sum().clamp_min(1e-12))
    return out,{'patch_counts':torch.bincount(ids.flatten(),minlength=len(t)).cpu().tolist(),'stft_projection_error':consistency}

def mid_side_oracle(t,g):
    m=t.mean(1);s=(t[:,0]-t[:,1])*.5;gm=g.mean(0);gs=(g[0]-g[1])*.5
    i=int((m-gm).square().mean(1).argmin());j=int((s-gs).square().mean(1).argmin());return torch.stack([m[i]+s[j],m[i]-s[j]]),[i,j]

def fixed_operator(x,prior,kind,p,device,row=None,x30=None):
    """Known-parameter diagnostic only. No clean waveform is used in inversion.
    Exact pointwise cases plus regularized complex EQ inverse. Unsupported operators return None.
    """
    x=checked(x,prior);prior=checked(prior,x)
    hg=float(p.get('headroom_gain',1.));
    if not np.isfinite(hg) or hg<=0:raise RuntimeError('Invalid operator headroom gain')
    if kind=='volume' and 'gain_dB' in p:
        gain=hg*10**(float(p['gain_dB'])/20);return checked(x/gain,x),'EXACT_KNOWN_GAIN',lambda z:z*gain
    if kind in ('destereo','mono') and 'side_scale' in p:
        scale=float(p['side_scale']);m=x.mean(0)/hg;s=(x[0]-x[1])*.5/hg
        if scale>1e-8:s=s/scale
        else:s=(prior[0]-prior[1])*.5
        def f(z):
            mid=z.mean(0);side=(z[0]-z[1])*.5*scale;return hg*np.stack([mid+side,mid-side])
        return checked(np.stack([m+s,m-s]),x),'EXACT_KNOWN_STEREO' if scale>1e-8 else 'KNOWN_MONO_MID_PROJECTION',f
    if kind=='clipping' and 'threshold' in p:
        th=float(p['threshold']);
        if th<=0:return None,'UNSUPPORTED_ZERO_THRESHOLD',None
        a=x/hg;mask=np.abs(a)>=th-max(1e-7,th*1e-6);y=a.copy();y[mask]=np.sign(a[mask])*np.maximum(th,np.sign(a[mask])*prior[mask]);return checked(y,x),'KNOWN_CLIP_PROJECTION',lambda z:np.clip(z,-th,th)*hg
    if kind=='mixed3' and len(p.get('components',[]))==3:
        c,d,v=p['components'];
        if [q.get('kind') for q in (c,d,v)]!=['clipping','destereo','volume']:return None,'UNSUPPORTED_CHAIN',None
        xx,_,fv=fixed_operator(x,prior,'volume',v,device);xx,_,fd=fixed_operator(xx,prior,'destereo',d,device);y,_,fc=fixed_operator(xx,prior,'clipping',c,device)
        if y is not None:return y,'KNOWN_CHAIN_PROJECTION',lambda z:fv(fd(fc(z)))
    # Known synthetic room response. The generator's actual seed/parameters are privileged.
    if row is not None and x30 is not None and kind in ('small_room','big_room','mixed_room'):
        from scipy.fft import rfft,irfft,next_fast_len
        rng=np.random.default_rng(int(row['seed'])); ir=None;gain=hg;fit=False
        if 'rt60_proxy' in p and 'wet' in p:
            rt=float(p['rt60_proxy']);tt=np.arange(int(SR*rt*1.3))/SR
            ir=rng.normal(size=(2,len(tt)))*np.exp(-6.91*tt/rt);ir[:,:int(.008*SR)]=0
            ir=ir/np.maximum(np.sqrt(np.sum(ir*ir,axis=1,keepdims=True)),EPS)
            ir*=float(p['wet']);ir[:,0]+=1-float(p['wet'])
        elif 'rt60_envelope' in p:
            rt=float(p['rt60_envelope']);tt=np.arange(int(SR*rt*1.5))/SR
            ir=rng.normal(size=(2,len(tt)))*np.exp(-6.91*tt/rt);ir[:,:int(.02*SR)]=0
            ir*=.6/np.maximum(np.sqrt(np.sum(ir*ir,axis=1,keepdims=True)),EPS);ir[:,0]=1.
            ir/=np.maximum(np.sqrt(np.sum(ir*ir,axis=1,keepdims=True)),EPS);fit=True
        if ir is not None:
            ir=ir.astype(np.float32);n=x30.shape[-1];left=10*SR;right=20*SR
            prior30=x30.copy();prior30[:,left:right]=prior
            if fit:
                f0=np.stack([signal.oaconvolve(prior30[c],ir[c])[:n] for c in range(2)])[:,left:right]
                trim=min(ir.shape[-1],x.shape[-1]//2);aa=f0[:,trim:];bb=x[:,trim:]
                gain=float(np.clip(np.sum(aa*bb,dtype=np.float64)/max(np.sum(aa*aa,dtype=np.float64),EPS),.25,4.))
            h=ir*gain; nf=next_fast_len(n+h.shape[-1]-1);H=rfft(h,n=nf,axis=-1);X=rfft(x30,n=nf,axis=-1);P=rfft(prior30,n=nf,axis=-1)
            reg=POLICY['known_operator_regularization'];y=irfft((H.conj()*X+reg*P)/(np.abs(H)**2+reg),n=nf,axis=-1)[:,:n][:,left:right]
            # Valid interior removes uncertain pre-window convolution context. Mark boundary outside by using observed samples only for diagnostic denominator handling below.
            def f(z):return np.stack([signal.oaconvolve(z[c],h[c])[:z.shape[-1]] for c in range(2)])
            f.trim=min(h.shape[-1]-1,x.shape[-1]//2)
            return checked(y,x),'KNOWN_SYNTHETIC_IR_GAIN_FIT' if fit else 'KNOWN_SYNTHETIC_IR_REGULARIZED',f
    if row is not None and x30 is not None and kind in ('compression','punch') and 'threshold' in p:
        # Nonlinear fixed-point inverse on native 30-second context; known threshold/ratio or severity.
        left=10*SR;right=20*SR;z=x30.copy()/hg;z[:,left:right]=prior
        width=int(SR*(.025 if kind=='compression' else .003));slow_width=int(.08*SR)
        def gain_for(a):
            env=np.sqrt(ndimage.uniform_filter1d(np.mean(a*a,axis=0),size=width).clip(0)+1e-12)
            if kind=='compression':return np.minimum(1.,(np.maximum(env,EPS)/max(float(p['threshold']),EPS))**(1/float(p['ratio'])-1))
            slow=ndimage.uniform_filter1d(env,size=slow_width);return np.minimum(1.,(np.maximum(env,EPS)/np.maximum(slow,EPS))**(-[.3,.7,1.2][int(row['severity'])-1]))
        for _ in range(POLICY['dynamics_inverse_iterations']):
            est=x30/(hg*np.maximum(gain_for(z),.05));z=(.5*z+.5*est).astype(np.float32)
        def f(a):return a*gain_for(a)*hg
        f.trim=slow_width
        return checked(z[:,left:right],x),'KNOWN_DYNAMICS_FIXED_POINT',f
    # Causal EQ filter response from verified synthetic operator metadata, with STFT diagonal approximation.
    nfft=2048; hop=512; freq=np.fft.rfftfreq(nfft,1/SR)
    def H(typ,hz):return signal.sosfreqz(signal.butter(3,hz,btype=typ,fs=SR,output='sos'),worN=freq,fs=SR)[1]
    h=None
    if {'filter','frequency','gain_dB'}<=p.keys():h=1+(10**(float(p['gain_dB'])/20)-1)*H(p['filter'],p['frequency'])
    elif 'cutoff' in p:h=H('lowpass',p['cutoff'])
    elif {'low','high'}<=p.keys():
        h=H('bandpass',[p['low'],p['high']]);
        for i,(lo,hi) in enumerate([(100,300),(700,1800),(3000,7000)]):
            if f'band_{i}_dB' in p:h*=1+(10**(p[f'band_{i}_dB']/20)-1)*H('bandpass',[lo,hi])
    elif 'curve' in p:
        pts=np.asarray(p['curve'],float);h=10**(np.interp(np.log(np.maximum(freq,1)),np.log(np.maximum(pts[:,0],1)),pts[:,1])/20)
    elif {'lo','hi','gain_db'}<=p.keys():
        def ramp(c):return .5-.5*np.cos(np.pi*np.clip((freq-.8*c)/(.4*c),0,1))
        mask=(ramp(p['lo']) if p['lo'] else 1.)*(1-ramp(p['hi']) if p['hi']<SR/2 else 1.);h=1+(10**(p['gain_db']/20)-1)*mask
    if h is None:return None,'UNSUPPORTED_OPERATOR',None
    win=torch.hann_window(nfft,device=device);ht=torch.as_tensor(h*hg,device=device,dtype=torch.complex64)[None,:,None];reg=POLICY['known_operator_regularization']
    def st(z):return torch.stft(torch.as_tensor(z,device=device,dtype=torch.float32),nfft,hop,window=win,return_complex=True)
    def inv(z):return torch.istft(z,nfft,hop,window=win,length=x.shape[-1]).cpu().numpy()
    a,b=st(x),st(prior);z=(ht.conj()*a+reg*b)/(ht.abs().square()+reg)
    return checked(inv(z),x),'KNOWN_EQ_APPROX_REGULARIZED',lambda q:inv(ht*st(q))

class Scorer:
    def __init__(self,g,x,kind,params,ns,device):
        self.g,self.x,self.k,self.p,self.ns,self.device=g,x,kind,params,ns,device
        self.gpu=torch.as_tensor(g,device=device);self.win=torch.hann_window(1024,device=device)
        self.gs=torch.stft(self.gpu,1024,256,window=self.win,return_complex=True)
        self.cache={};self.tasks=['clipping','destereo','volume'] if kind=='mixed3' else ['muddiness','compression'] if kind=='mixed2' else ['destereo'] if kind=='mono' else [] if kind=='clean' else [kind]
        self.gf={k:ns['paper_feature'](g,k) for k in self.tasks}
        self.input_err=self.artifact(x);self.in_nmse=nmse(x,g)
        self.forward=None;self.operator_status='UNSUPPORTED_OPERATOR'
    def artifact(self,y):
        result={}
        for k in self.tasks:
            v=self.ns['paper_distance'](self.ns['paper_feature'](y,k),self.gf[k],k)
            if v is not None and np.isfinite(v):result[k+'_paper']=float(v)
        if self.k=='clipping' and 'threshold' in self.p:
            mask=np.abs(self.g)>float(self.p['threshold']);
            if mask.any():result['clipped_region_nmse']=nmse(y[mask],self.g[mask])
        return result
    def light(self,y):
        import hashlib
        h=hashlib.sha256(np.ascontiguousarray(y,dtype='<f4').tobytes()).hexdigest()
        if h in self.cache:return self.cache[h]
        err=self.artifact(y);ratios={k:err[k]/v for k,v in self.input_err.items() if k in err and v>1e-8};gain=1-float(np.mean(list(ratios.values()))) if ratios else None
        n=nmse(y,self.g);c=change(y,self.x);is_copy=bool(np.array_equal(y,self.x));effective_copy=c<=POLICY['effective_change_min'];peak=float(np.abs(y).max());peak_ok=peak<=max(1.,float(np.abs(self.x).max()))+1e-5
        good=(not effective_copy and gain is not None and gain>=POLICY['min_artifact_reduction'] and all(v<=1+POLICY['max_component_harm'] for v in ratios.values()) and n<=self.in_nmse*(1-POLICY['min_nmse_reduction']) and peak_ok) if self.k!='clean' else False
        out={'wave_sha256':h,'NMSE':n,'MSE':power(y-self.g),'relative_change':c,'raw_copy':is_copy,'effective_copy':bool(effective_copy),'artifact_error':err,'input_artifact_error':self.input_err,'artifact_ratio':ratios,'artifact_reduction':gain,'peak':peak,'peak_ok':bool(peak_ok),'success':bool(good)}
        self.cache[h]=out;return out
    def full(self,y):
        out=dict(self.light(y));a=torch.as_tensor(y,device=self.device);g=self.gpu
        zz=torch.stft(a,1024,256,window=self.win,return_complex=True);ref=self.gs
        out['complex_stft_nmse']=float((zz-ref).abs().square().sum()/ref.abs().square().sum().clamp_min(EPS));out['magnitude_stft_nmse']=float((zz.abs()-ref.abs()).square().sum()/ref.abs().square().sum().clamp_min(EPS))
        # Complex phase error weighted by reference power; no reference alignment or gain adjustment.
        out['phase_error']=float(((1-torch.cos(zz.angle()-ref.angle()))*ref.abs().square()).sum()/ref.abs().square().sum().clamp_min(EPS))
        av=a.flatten();gv=g.flatten();proj=(av@gv)/(gv@gv).clamp_min(EPS)*gv
        out['SI_SDR_dB']=float(10*torch.log10((proj.square().sum()+EPS)/((av-proj).square().sum()+EPS)))
        out['SDR_dB']=float(-10*np.log10(max(out['NMSE'],EPS)))
        out['rms_error_dB']=float(abs(10*np.log10(max(power(y),EPS)/max(power(self.g),EPS))))
        out['mid_NMSE']=nmse(y.mean(0),self.g.mean(0));out['side_NMSE']=nmse((y[0]-y[1])*.5,(self.g[0]-self.g[1])*.5)
        if self.k=='clipping' and 'threshold' in self.p:
            mask=np.abs(self.g)>float(self.p['threshold']);out['preserved_region_NMSE']=nmse(y[~mask],self.g[~mask]) if (~mask).any() else None;out['corrupted_region_NMSE']=nmse(y[mask],self.g[mask]) if mask.any() else None
        if self.forward is not None:
            redeg=self.forward(y);trim=int(getattr(self.forward,'trim',0));end=y.shape[-1]-trim if trim and 'DYNAMICS' in self.operator_status else y.shape[-1]
            out['redeg_NMSE']=nmse(redeg[:,trim:end],self.x[:,trim:end]);out['redeg_trim_samples']=trim
        else:out['redeg_NMSE']=None;out['redeg_trim_samples']=None
        return out

def run_oracles(waves,g,x,row,params,ns,device,x30=None):
    # Pool is frozen before seeing the case's GT. Raw COPY is evidence only, not a degraded restored output.
    assert set(POOL)<=set(waves)
    scorer=Scorer(g,x,row['kind'],params,ns,device);scores={k:scorer.light(waves[k]) for k in POOL}
    all_names=list(POOL);non_names=[k for k in RAW+tuple('SAFE_'+v for v in RAW) if row['kind']=='clean' or not scores[k]['effective_copy']]
    # Deduplicate exact waveform hashes for optimization, retain original method metrics.
    def unique(names):
        seen=set();out=[]
        for k in names:
            h=scores[k]['wave_sha256']
            if h not in seen:out.append(k);seen.add(h)
        return out
    all_names=unique(all_names);non_names=unique(non_names);out=dict(waves);details={};failed={}
    def add(name,y,meta):
        if y is None:failed[name]=str(meta);return
        if torch.is_tensor(y):y=y.detach().cpu().numpy()
        out[name]=checked(y,x);details[name]=meta
    def best(names):return min(names,key=lambda k:scores[k]['NMSE'])
    for name,names in [('GLOBAL_WITH_COPY',all_names),('GLOBAL_NO_COPY',non_names)]:
        if names:k=best(names);add(name,waves[k],{'source':k})
        else:add(name,None,'NO_NONCOPY_CANDIDATE')
    tg=torch.as_tensor(g,device=device)
    for names,suffix in [(non_names,'NO_INPUT'),(all_names,'WITH_INPUT')]:
        variants=['GLOBAL_CONVEX_'+suffix,'LOCAL_TIME_'+suffix,'TF_'+suffix]
        if not names:
            for v in variants:add(v,None,'NO_NONCOPY_CANDIDATE')
            continue
        t=torch.as_tensor(np.stack([waves[k] for k in names]),device=device)
        for v,fn in zip(variants,(convex_oracle,time_oracle,tf_oracle)):
            y,info=fn(t,tg);add(v,y,{'sources':names,'weights_or_selection':info})
        if suffix=='WITH_INPUT':
            y,info=mid_side_oracle(t,tg);add('MID_SIDE_ORACLE',y,{'sources':names,'indices':info})
        del t
    # Prior for known-operator diagnostic: GT-selected smooth TF output, explicit privileged use.
    prior=out['TF_WITH_INPUT'];op,op_status,forward=fixed_operator(x,prior,row['kind'],params,device,row,x30);scorer.forward=forward;scorer.operator_status=op_status
    add('OPERATOR_PRIOR',op,{'operator':op_status,'prior':'TF_WITH_INPUT'} if op is not None else op_status)
    if op is not None:
        # Choose strength from a fixed grid; oracle only. This is not a blind policy.
        options=[checked(prior+a*(op-prior),x) for a in (.25,.5,.75,1.)]
        i=min(range(len(options)),key=lambda j:scorer.light(options[j])['NMSE']);add('RECOVERABILITY_ORACLE',options[i],{'operator':op_status,'alpha':(.25,.5,.75,1.)[i]})
    else:add('RECOVERABILITY_ORACLE',None,op_status)
    base=list(POOL)+['GLOBAL_NO_COPY','GLOBAL_CONVEX_NO_INPUT','GLOBAL_CONVEX_WITH_INPUT','LOCAL_TIME_NO_INPUT','LOCAL_TIME_WITH_INPUT','TF_NO_INPUT','TF_WITH_INPUT','MID_SIDE_ORACLE']
    for name,allowed in [('TRACE_CONSTRAINED_ORACLE',base),('TRACE_PRIVILEGED_ORACLE',base+['OPERATOR_PRIOR','RECOVERABILITY_ORACLE'])]:
        if row['kind']=='clean':add(name,x,{'source':'COPY','status':'CLEAN_IDENTITY_CONTROL'});continue
        candidates=[k for k in allowed if k in out and scorer.light(out[k])['success']]
        if candidates:
            k=min(candidates,key=lambda k:scorer.light(out[k])['NMSE']);add(name,out[k],{'source':k,'status':'ARTIFACT_AND_FIDELITY_PASS'})
        else:add(name,None,'NO_RESTORATION_PASSED_CONSTRAINTS')
    records=[];memo={}
    for name in METHODS:
        if name not in out:
            records.append({'method':name,'status':'UNAVAILABLE_OR_FAILED','reason':failed.get(name,'MISSING'),'success':False,'raw_copy':None,'effective_copy':None,'NMSE':None,'artifact_reduction':None,'operator_status':op_status});continue
        y=out[name];h=scorer.light(y)['wave_sha256'];
        if h not in memo:memo[h]=scorer.full(y)
        rec={**memo[h],'method':name,'status':'CLEAN_CONTROL' if row['kind']=='clean' else 'EVALUATED','operator_status':op_status,'details':details.get(name,{})}
        if name=='GT':rec['success']=False
        records.append(rec)
    return records,out,{'operator':op_status,'available_methods':len(out),'failures':failed}
