"""TRACE-C1: counterfactual directional observability, not a proof of identifiability.
Blind full-band reconstruction; supervised physical signatures and local predictive distributions.
One frozen representation shared by four matched restoration arms in each job.
"""
from next_common import *
from torch import nn
import math,gc,random,collections,functools

from protocol_c1 import *

# Simulator uses fixed operator parameters throughout each counterfactual pair. No GT-normalized clipping threshold.
def sample_op(f,r):
    p,q={'gain':(r.uniform(-15,5),0),'spectral':(r.choice([-1,1])*r.uniform(3,9),r.uniform(.05,.50)),
         'echo':(r.uniform(.10,.45),r.uniform(.01,.16)),'clip':(r.uniform(.08,.40),r.uniform(.85,1.15)),
         'dynamics':(r.uniform(1.4,3.5),r.uniform(.05,.20)),'stereo':(r.uniform(.25,.95),r.uniform(-.08,.08)),
         'bandwidth':(r.uniform(.25,.8),r.uniform(3,6)),'room':(r.uniform(.15,.70),r.uniform(.10,.50))}[f]
    return op_spec(f,p,q,r.integers(0,2**31-1))

def draw_chain(r,allowed):
    u=r.random();pairs=[p for p in PAIRS_TRAIN if set(p)<=set(allowed)]
    if u<.15:fs=()
    elif u<.43 and pairs:fs=pairs[int(r.integers(len(pairs))) ]
    else:fs=(allowed[int(r.integers(len(allowed)))],)
    return [sample_op(f,r) for f in fs]

def transform(x,chain,sr):
    for op in chain:
        f,p,q,seed,impl=[op[k] for k in ('family','p','q','seed','impl')]; n=x.shape[-1]
        if f=='gain':x=x*10**(p/20)
        elif f in ('spectral','bandwidth'):
            pad=min(n-1,max(32,sr//30));a=F.pad(x,(pad,pad),mode='reflect');v=torch.linspace(0,1,a.shape[-1]//2+1,device=x.device,dtype=x.dtype)
            if f=='spectral':h=torch.pow(10.,p*(torch.sigmoid((v-q)*18) if impl else torch.exp(-.5*((v-q)/.09)**2))/20)
            else:h=(v<=p).to(x.dtype) if impl else (1+(v/p)**(2*q)).rsqrt()
            x=torch.fft.irfft(torch.fft.rfft(a)*h,n=a.shape[-1])[...,pad:pad+n]
        elif f=='echo':
            def delay(a,d):return F.pad(a,(d,0))[...,:n] if d<n else torch.zeros_like(a)
            d=max(1,round(q*sr));y=x+p*delay(x,d);x=y+(.55*p*delay(x,2*d) if impl else 0)
        elif f=='clip':x=torch.where(x>=0,p*torch.tanh(x/p),p*q*torch.tanh(x/(p*q))) if impl else x.clamp(-p*q,p)
        elif f=='dynamics':
            env=b.env(x,max(3,int(sr*.02)));v=env/max(q,1e-5);factor=(1+v.square()).pow((1/p-1)/2) if impl else v.clamp_min(1).pow(1/p-1);x=x*factor
        elif f=='stereo':
            mid=x.mean(1,keepdim=True);side=(x[:,0:1]-x[:,1:2])*.5*p;x=torch.cat([(mid+side)*(1+q),(mid-side)*(1-q)],1)
        elif f=='room':
            L=max(2,int(sr*min(1.5,max(.1,p*1.1))));r=np.random.default_rng(seed);t=np.arange(L,dtype=np.float64)/sr;h=r.normal(size=(2,L))*np.exp(-6.91*t/p);h[:,:max(1,int(.006*sr))]=0
            if impl:
                mask=np.zeros(L);idx=r.choice(np.arange(max(1,int(.006*sr)),L),min(64,max(1,L-max(1,int(.006*sr)))),replace=False);mask[idx]=1;h*=mask
            h*=q/np.maximum(np.linalg.norm(h,axis=-1,keepdims=True),1e-9);h[:,0]+=1-q;hh=torch.as_tensor(h,dtype=x.dtype,device=x.device);Lfft=2**math.ceil(math.log2(n+L-1));x=torch.fft.irfft(torch.fft.rfft(x,n=Lfft)*torch.fft.rfft(hh,n=Lfft),n=Lfft)[...,:n]
        else:raise ValueError(f)
    return x

# CPU reference for the NEW panel only. Fixed NumPy float64 arithmetic and a fixed output grid
# avoid device-dependent FFT/cumsum float32 bytes. M19 remains unmodified. The derivative teacher
# measures the unquantized operator (not the output quantizer). Identity remains byte-exact.
def reference_raw(x,chain,sr):
    a=np.asarray(x,dtype=np.float64).copy();n=a.shape[-1]
    for op in chain:
        f,p,q,seed,impl=[op[k] for k in ('family','p','q','seed','impl')]
        if f=='gain':a=a*10**(p/20)
        elif f in ('spectral','bandwidth'):
            pad=min(n-1,max(32,sr//30));v=np.pad(a,((0,0),(0,0),(pad,pad)),mode='reflect');u=np.linspace(0,1,v.shape[-1]//2+1)
            if f=='spectral':h=10**(p*(1/(1+np.exp(-(u-q)*18)) if impl else np.exp(-.5*((u-q)/.09)**2))/20)
            else:h=(u<=p).astype(np.float64) if impl else (1+(u/p)**(2*q))**-.5
            a=np.fft.irfft(np.fft.rfft(v)*h,n=v.shape[-1])[...,pad:pad+n]
        elif f=='echo':
            def delay(v,k):return np.pad(v,((0,0),(0,0),(k,0)))[...,:n] if k<n else np.zeros_like(v)
            k=max(1,round(q*sr));y=a+p*delay(a,k);a=y+(.55*p*delay(a,2*k) if impl else 0)
        elif f=='clip':a=np.where(a>=0,p*np.tanh(a/p),p*q*np.tanh(a/(p*q))) if impl else np.clip(a,-p*q,p)
        elif f=='dynamics':
            k=int(max(3,int(sr*.02)))|1;h=k//2;v=np.pad(np.mean(a*a,axis=1,keepdims=True),((0,0),(0,0),(h,h)));cs=np.pad(np.cumsum(v,axis=-1),((0,0),(0,0),(1,0)));i=np.arange(n);count=np.maximum(1,np.minimum(i+h+1,n)-np.maximum(i-h,0));e=np.sqrt(np.maximum((cs[...,k:]-cs[...,:-k])/count,1e-9));v=e/max(q,1e-5);a=a*((1+v*v)**((1/p-1)/2) if impl else np.maximum(v,1)**(1/p-1))
        elif f=='stereo':
            mid=a.mean(1,keepdims=True);side=(a[:,0:1]-a[:,1:2])*.5*p;a=np.concatenate([(mid+side)*(1+q),(mid-side)*(1-q)],1)
        elif f=='room':
            L=max(2,int(sr*min(1.5,max(.1,p*1.1))));r=np.random.default_rng(seed);t=np.arange(L,dtype=np.float64)/sr;h=r.normal(size=(2,L))*np.exp(-6.91*t/p);h[:,:max(1,int(.006*sr))]=0
            if impl:
                mask=np.zeros(L);idx=r.choice(np.arange(max(1,int(.006*sr)),L),min(64,max(1,L-max(1,int(.006*sr)))),replace=False);mask[idx]=1;h*=mask
            h*=q/np.maximum(np.linalg.norm(h,axis=-1,keepdims=True),1e-9);h[:,0]+=1-q;Lfft=2**math.ceil(math.log2(n+L-1));a=np.fft.irfft(np.fft.rfft(a,n=Lfft)*np.fft.rfft(h,n=Lfft),n=Lfft)[...,:n]
        else:raise ValueError(f)
    return a

def reference_wave(x,chain,sr):
    if not chain:return x.detach().cpu().clone()
    a=reference_raw(x.detach().cpu().numpy(),chain,sr);a=np.rint(a*2**20)/2**20;return torch.from_numpy(a.astype(np.float32))
def reference_sensitivity(x,chain,sr,delta):
    a=x.detach().cpu().numpy().astype(np.float64);d=delta.detach().cpu().numpy().astype(np.float64);v=reference_raw(a+d,chain,sr)-reference_raw(a-d,chain,sr);rat=np.sum(v*v,axis=(1,2))/(4*np.maximum(np.sum(d*d,axis=(1,2)),1e-15));return np.clip(.5*np.log(np.maximum(rat,np.exp(-14))),-7,3)

def mid_side(x):return torch.stack([(x[:,0]+x[:,1])*2**-.5,(x[:,0]-x[:,1])*2**-.5],1)
def tile_fft(x,block):
    assert x.shape[-1]%block==0
    return torch.fft.rfft(mid_side(x).reshape(len(x),2,-1,block),norm='ortho')
@functools.lru_cache(maxsize=8)
def band_slices(block):
    bins=np.linspace(0,1,block//2+1);return [np.where((bins>=a)&(bins<z))[0] for a,z in zip(EDGES[:-1],EDGES[1:])]
def band_mean(v,block):
    return torch.stack([v[...,int(i[0]):int(i[-1])+1].mean(-1) for i in band_slices(block)],-1).permute(0,1,3,2).reshape(len(v),C,-1)
def power(x,block):return band_mean(tile_fft(x,block).abs().square(),block)
def distortion(x,y,block):
    # Log1p per-tile band error amplitude / clean band amplitude. Floor is a fixed absolute power.
    return torch.log1p((power(y-x,block)/(power(x,block)+1e-6)).clamp_min(0).sqrt()).clamp(0,5)
def make_anchor(n,block,device):
    # Fixed, content-independent stereo probe; varied envelope and independent M/S components.
    r=np.random.default_rng(20261215);a=r.normal(size=(2,n)).astype('float32');env=np.tile(np.array([.025,.09,.22,.4],np.float32),math.ceil(n/block/4))[:n//block];a*=np.repeat(env,block)[None];return torch.from_numpy(a[None]).to(device)
def signature(anchor,chain,sr,block):
    y=transform(anchor,chain,sr);a=tile_fft(anchor,block);c=tile_fft(y,block);p=band_mean(a.abs().square(),block);q=band_mean(c.abs().square(),block);corr=band_mean((a.conj()*c).real,block)/(p*q+1e-12).sqrt();lg=(.5*(q+1e-10).log()-.5*(p+1e-10).log()).clamp(-7,3)
    return torch.cat([lg.mean(-1)/3,lg.std(-1,unbiased=False)/3,corr.mean(-1)],1)

def directions(x,block,cells,tiles,seeds,eps):
    # Unit-RMS real band-limited within each disjoint time tile, exactly supported there; not a global Fourier eigenvector.
    out=np.zeros(tuple(x.shape),np.float32);sc=x.square().mean((1,2)).sqrt().clamp_min(.001).detach().cpu().numpy();bs=band_slices(block)
    for i,(c,t,s) in enumerate(zip(cells,tiles,seeds)):
        r=np.random.default_rng(int(s));f=np.fft.rfft(r.normal(size=block));mask=np.zeros(len(f));mask[bs[int(c)%6]]=1;v=np.fft.irfft(f*mask,n=block);v=(v/max(np.sqrt(np.mean(v*v)),1e-10)*float(sc[i])*eps*2**-.5).astype(np.float32);j=int(t)*block;out[i,0,j:j+block]=v;out[i,1,j:j+block]=v if int(c)<6 else -v
    return torch.from_numpy(out).to(x.device)
def sensitivity(x,chain,sr,delta):
    # Whole-output norm includes temporal spread. A directional local sensitivity proxy only.
    v=transform(x+delta,chain,sr)-transform(x-delta,chain,sr);rat=v.square().sum((1,2))/(4*delta.square().sum((1,2)).clamp_min(1e-15));return (.5*rat.clamp_min(math.exp(-14)).log()).clamp(-7,3)

def select(a,cells,tiles):return a[torch.arange(len(a),device=a.device),torch.as_tensor(cells,device=a.device),torch.as_tensor(tiles,device=a.device)]

def canaries(sr,block,device):
    n=block*4;x=make_anchor(n,block,device);d=directions(x,block,[8],[1],[123],.02);idt=sensitivity(x,[],sr,d);gain=sensitivity(x,[op_spec('gain',20*math.log10(.5),0)],sr,d);mono=sensitivity(x,[op_spec('stereo',0,0)],sr,d);md=transform(x+d,[op_spec('stereo',0,0)],sr)-transform(x-d,[op_spec('stereo',0,0)],sr)
    ensure(abs(float(idt))<1e-3 and abs(float(gain)-math.log(.5))<1e-3 and float(mono)<-6.5,'Directional observability canary failed')
    ensure(float(md.abs().max())<1e-6,'Mono collision canary failed')
    # Different clean sources and different gain operators can also yield the same observation.
    ambiguity=float((transform(2*x,[op_spec('gain',20*math.log10(.5),0)],sr)-x).abs().max());ensure(ambiguity<1e-6,'Blind gain ambiguity canary')
    sat=torch.full_like(x,.4);sd=directions(sat,block,[3],[1],[122],.02);cl=sensitivity(sat,[op_spec('clip',.1,1)],sr,sd);ensure(float(cl)<-6.5,'Saturated clip canary failed');return dict(identity=float(idt),half_gain=float(gain),mono_side=float(mono),saturated_clip=float(cl),mono_collision_max_error=float(md.abs().max()),gain_ambiguity_max_error=ambiguity)

class Representation(nn.Module):
    def __init__(self,block,width):
        super().__init__();self.block=block;self.local=nn.Sequential(nn.Conv1d(C*3+4,width,5,padding=2),nn.SiLU(),nn.Conv1d(width,width,5,padding=4,dilation=2),nn.SiLU(),nn.Conv1d(width,width,5,padding=8,dilation=4),nn.SiLU());self.global_head=nn.Sequential(nn.Linear(width*2,width*2),nn.LayerNorm(width*2),nn.SiLU(),nn.Linear(width*2,Z));self.head=nn.Sequential(nn.Conv1d(width+Z,width,3,padding=1),nn.SiLU(),nn.Conv1d(width,4*C,1))
    def features(self,y):
        v=power(y,self.block);p=v.clamp_min(1e-10).log()*.25;d=F.pad(p[...,1:]-p[...,:-1],(1,0));norm=p-p.mean(-1,keepdim=True);a=mid_side(y).reshape(len(y),2,-1,self.block);r=a.square().mean(-1).clamp_min(1e-9).sqrt();crest=a.abs().amax(-1)/r;raw=torch.cat([p,d,norm,r.clamp_min(1e-8).log(),crest.log1p()],1);return self.local(raw)
    def forward(self,y,override=None):
        h=self.features(y);z=self.global_head(torch.cat([h.mean(-1),h.std(-1,unbiased=False)],1)) if override is None else override
        z=z.clamp(-4,4);t=self.head(torch.cat([h,z[...,None].expand(-1,-1,h.shape[-1])],1));dm,ds,sm,ss=t.chunk(4,1);dm=5*torch.sigmoid(dm);sm=-2+5*torch.tanh(sm);ds=.05+2.95*torch.sigmoid(ds);ss=.05+2.95*torch.sigmoid(ss);return z,dm,ds,sm,ss

def nll(mu,sig,target):return (.5*((target-mu)/sig).square()+sig.log()).mean()

class Restorer(nn.Module):
    """Identical architecture in all arms; polyphase packing preserves original 44.1k samples.
    Conditioning tensors are frozen semantic predictions; no threshold gate, no task selection.
    """
    def __init__(self,w):
        super().__init__();self.pack=8;self.e0=nn.Conv1d(16,w,7,padding=3);self.e1=nn.Conv1d(w,w*2,9,4,4);self.e2=nn.Conv1d(w*2,w*3,9,4,4);self.e3=nn.Conv1d(w*3,w*4,9,4,4);self.cond=nn.Conv1d(Z+4*C,w*8,1);self.blocks=nn.ModuleList(nn.Conv1d(w*4,w*4,3,padding=k,dilation=k) for k in (1,2,4,8,16,32,64));self.u2=nn.Conv1d(w*7,w*3,5,padding=2);self.u1=nn.Conv1d(w*5,w*2,5,padding=2);self.u0=nn.Conv1d(w*3,w,5,padding=2);self.last=nn.Conv1d(w,16,7,padding=3);nn.init.normal_(self.last.weight,std=.002);nn.init.zeros_(self.last.bias)
    def forward(self,y,c):
        n=y.shape[-1];p=F.pad(y,(0,(-n)%8));B,_,L=p.shape;a=F.silu(self.e0(p.reshape(B,2,L//8,8).permute(0,1,3,2).reshape(B,16,L//8)));b0=F.silu(self.e1(a));c0=F.silu(self.e2(b0));h=F.silu(self.e3(c0));gain,bias=self.cond(F.interpolate(c,size=h.shape[-1],mode='linear',align_corners=False)).chunk(2,1);h=h*(1+.5*gain.tanh())+bias
        for l in self.blocks:h=h+.35*F.silu(l(h))
        def up(h,s,l):return F.silu(l(torch.cat([F.interpolate(h,size=s.shape[-1],mode='linear',align_corners=False),s],1)))
        h=up(h,c0,self.u2);h=up(h,b0,self.u1);h=up(h,a,self.u0);delta=self.last(h).reshape(B,2,8,L//8).permute(0,1,3,2).reshape(B,2,L)[...,:n];return y+delta

def conditioning(enc,arm):
    z,dm,ds,sm,ss=enc;z=z[...,None].expand(-1,-1,dm.shape[-1]);zero=torch.zeros_like(dm)
    if arm=='DIRECT':return torch.cat([torch.zeros_like(z),zero,zero,zero,zero],1)
    if arm=='OPERATOR':return torch.cat([z,zero,zero,zero,zero],1)
    if arm in ('DISTORTION','LRR_NEUTRAL'):return torch.cat([z,dm/5,ds/3,zero,zero],1)
    if arm=='LRR_PERMUTE':sm=torch.roll(sm,shifts=(6,max(1,sm.shape[-1]//2)),dims=(1,2));ss=torch.roll(ss,shifts=(6,max(1,ss.shape[-1]//2)),dims=(1,2))
    return torch.cat([z,dm/5,ds/3,sm/7,ss/3],1)

def nm(a,g):return (a-g).square().mean((1,2))/g.square().mean((1,2)).clamp_min(1e-8)
def rec_loss(a,g,y,clean):
    # Same waveform, multi-resolution low-band and harm/identity objectives for ALL arms.
    loss=torch.log1p(nm(a,g)).mean()
    for k in (8,64):
        loss=loss+.12*torch.log1p(nm(F.avg_pool1d(a,k),F.avg_pool1d(g,k))).mean()
    loss=loss+.1*torch.relu(nm(a,g)-nm(y,g)*1.05).mean()+2*(torch.log1p(nm(a,g))*clean).mean();return loss

@torch.no_grad()
def batch_data(tracks,keys,sr,n,block,seed,step,pairs,allowed,device,teacher):
    r=np.random.default_rng(seed*1000003+step);xs=[];ys=[];zs=[];clean=[];ds=[];sens=[];cs=[];ts=[];oplog=[];anchor=make_anchor(n,block,device) if teacher else None
    for j in range(pairs):
        chain=draw_chain(r,allowed);ensure(set(t['family'] for t in chain)<=set(allowed),'Held-out operator leaked into training');oplog.append(chain);a=[]
        for k in r.choice(keys,2,replace=False):
            for _ in range(20):
                start=int(r.integers(0,tracks[k].shape[-1]-n+1));x=b.get_patch(tracks,k,start,n)
                if np.mean(x*x)>1e-6:break
            a.append(x)
        x=torch.from_numpy(np.stack(a)).to(device);y=transform(x,chain,sr);xs.append(x);ys.append(y);clean.extend([float(not chain)]*2)
        # Always draw the same RNG values, even when no teacher is needed. Matched restoration data across all arms.
        cc=r.integers(C,size=2);tt=r.integers(n//block,size=2);se=r.integers(0,2**31-1,size=2)
        if teacher:
            delta=directions(x,block,cc,tt,se,.02);s=sensitivity(x,chain,sr,delta);zs.append(signature(anchor,chain,sr,block).expand(2,-1));ds.append(distortion(x,y,block));sens.append(s);cs.extend(cc.tolist());ts.extend(tt.tolist())
    x=torch.cat(xs);y=torch.cat(ys);base=(x,y,torch.tensor(clean,device=device),oplog)
    if teacher:return (*base,torch.cat(zs),torch.cat(ds),torch.cat(sens),cs,ts)
    return base

def save_step(st,name,net,opt,hist,step,exposure):st.checkpoint(name,dict(method=name,step=step,model=net.state_dict(),optimizer=opt.state_dict(),history=hist,exposure=dict(exposure)));st.tick(True)
def count_exposure(counter,chains):
    for chain in chains:
        counter.update(['identity'] if not chain else [op['family'] for op in chain])
def resume(st,name,net,opt,steps):
    ck=st.load_checkpoint(name)
    if ck:
        ensure(ck['method']==name and 0<=ck['step']<=steps,'Bad checkpoint');net.load_state_dict(ck['model'],strict=True);opt.load_state_dict(ck['optimizer']);print('[RESUME]',name,ck['step'],flush=True);return ck['step'],ck['history'],collections.Counter(ck['exposure'])
    return 0,[],collections.Counter()
def train_encoder(tracks,split,sr,n,block,width,seed,allowed,d,steps,pairs,st,cfg):
    torch.manual_seed(seed+1000);net=Representation(block,width).to(d);opt=torch.optim.AdamW(net.parameters(),lr=3e-4,weight_decay=1e-4);begin,hist,exposure=resume(st,'ENCODER',net,opt,steps);last=time.monotonic();net.train()
    for i in range(begin,steps):
        x,y,cl,oplog,zt,dt,ss,cc,tt=batch_data(tracks,split['fit'],sr,n,block,seed+10000,i,pairs,allowed,d,True);count_exposure(exposure,oplog);z,dm,ds,sm,sd=net(y);lz=F.smooth_l1_loss(z,zt);align=(z[0::2]-z[1::2]).square().mean();ld=nll(dm,ds,dt);ls=nll(select(sm,cc,tt),select(sd,cc,tt),ss);loss=lz+.15*align+.20*ld+.20*ls
        ensure(torch.isfinite(loss).item(),'Nonfinite encoder loss');opt.zero_grad(set_to_none=True);loss.backward();gn=nn.utils.clip_grad_norm_(net.parameters(),5,error_if_nonfinite=True);opt.step()
        if i%25==0 or i+1==steps:
            hist.append(dict(step=i+1,loss=float(loss.detach()),signature=float(lz.detach()),dist_nll=float(ld.detach()),sens_nll=float(ls.detach()),pair_alignment=float(align.detach()),grad=float(gn),exposure=dict(exposure)));print('[TRAIN ENCODER]',i+1,steps,hist[-1],flush=True)
        if i+1==steps or time.monotonic()-last>=cfg['CHECKPOINT_INTERVAL_SEC']:save_step(st,'ENCODER',net,opt,hist,i+1,exposure);last=time.monotonic()
    return net.eval().requires_grad_(False),hist

def train_arm(arm,enc,tracks,split,sr,n,block,w,seed,allowed,d,steps,pairs,st,cfg):
    torch.manual_seed(seed+2000);net=Restorer(w).to(d);opt=torch.optim.AdamW(net.parameters(),lr=2e-4,weight_decay=1e-4);begin,hist,exposure=resume(st,arm,net,opt,steps);last=time.monotonic();net.train()
    for i in range(begin,steps):
        x,y,cl,oplog=batch_data(tracks,split['fit'],sr,n,block,seed+20000,i,pairs,allowed,d,False);count_exposure(exposure,oplog)
        with torch.no_grad():c=conditioning(enc(y),arm)
        out=net(y,c);loss=rec_loss(out,x,y,cl);ensure(torch.isfinite(loss).item(),'Nonfinite reconstruction loss');opt.zero_grad(set_to_none=True);loss.backward();gn=nn.utils.clip_grad_norm_(net.parameters(),5,error_if_nonfinite=True);opt.step()
        if i%25==0 or i+1==steps:
            hist.append(dict(step=i+1,loss=float(loss.detach()),nmse=float(nm(out,x).mean().detach()),grad=float(gn),exposure=dict(exposure)));print('[TRAIN]',arm,i+1,steps,hist[-1],flush=True)
        if i+1==steps or time.monotonic()-last>=cfg['CHECKPOINT_INTERVAL_SEC']:save_step(st,arm,net,opt,hist,i+1,exposure);last=time.monotonic()
    return net.eval().requires_grad_(False),hist

# Exact fixed validation challenge panel: same clean crop and fixed parameter for each matched contrast.

def patch_for(r,tracks,n,sr):
    a=tracks[r['track']];start=min(max(0,a.shape[-1]-n),20*sr if a.shape[-1]>25*sr else sr);x=torch.from_numpy(np.ascontiguousarray(a[:,start:start+n]))[None];ensure(x.shape[-1]==n,'Panel patch shape');return x

def wavehash(x):return m.arrays_hash(np.ascontiguousarray(x.detach().cpu().numpy()[0]))

@torch.no_grad()
def probe_case(r,tracks,n,sr,block,enc,d,probes):
    # CPU-only deterministic simulator and teacher for validation across GPU types.
    x=patch_for(r,tracks,n,sr);chain=r['chain'];y=reference_wave(x,chain,sr);z,dm,ds,sm,ss=enc(y.to(d));zt=signature(make_anchor(n,block,torch.device('cpu')),chain,sr,block)[0];dt=distortion(x,y,block);out=[]
    for j in range(probes):
        rng=np.random.default_rng(r['seed']*19+j);cell=(r['seed']+3*j)%C;tile=int(rng.integers(n//block));seed=int(rng.integers(0,2**31-1));delta=directions(x,block,[cell],[tile],[seed],.02);truth=float(reference_sensitivity(x,chain,sr,delta)[0]);fine=float(reference_sensitivity(x,chain,sr,delta*.5)[0]) if j==0 else None
        out.append(dict(probe=j,cell=cell,tile=tile,s_truth=truth,s_half_eps=fine,s_mean=float(sm[0,cell,tile]),s_sigma=float(ss[0,cell,tile]),d_truth=float(dt[0,cell,tile]),d_mean=float(dm[0,cell,tile]),d_sigma=float(ds[0,cell,tile])))
    feat=power(y,block).clamp_min(1e-10).log().mean(-1)[0].tolist()
    return dict(case_id=r['case_id'],track=r['track'],op_id=r['op_id'],family=r['family'],regime=r['regime'],input_sha=wavehash(y),gt_sha=wavehash(x),z=z[0].cpu().tolist(),z_truth=zt.tolist(),raw_descriptor=feat,probes=out)

def calib_plan(keys,mode,allowed):
    return [r for r in panel_plan(keys,mode) if r['regime'] in ('id','identity') and set(s['family'] for s in r['chain'])<=set(allowed)]
def calibration(records):
    probes=pd.DataFrame([p for r in records for p in r['probes']]);ensure(len(probes)>0,'No calibration probes');means={};scale={}
    for k in ('s','d'):
        q=probes.groupby('cell')[k+'_truth'].mean();glob=float(probes[k+'_truth'].mean());means[k]=[float(q.get(i,glob)) for i in range(C)];scale[k]=float(np.sqrt(np.mean(((probes[k+'_truth']-probes[k+'_mean'])/probes[k+'_sigma'])**2)).clip(.25,4))
    z=np.asarray([r['z_truth'] for r in records]);raw=np.asarray([r['raw_descriptor'] for r in records]);pred=np.asarray([r['z'] for r in records]);return dict(means=means,scale=scale,z_prior=z.mean(0).tolist(),z_std=np.maximum(z.std(0),.1).tolist(),raw_std=np.maximum(raw.std(0),.1).tolist(),z_pred_std=np.maximum(pred.std(0),.1).tolist(),n_cases=len(records),n_probes=len(probes),calibration_scope='eligible ID singles and identity only; held-out families excluded; no reconstruction model selection')

@torch.no_grad()
def panel_metrics(r,tracks,n,sr,block,enc,nets,d,diag,donor,mismatch):
    x=patch_for(r,tracks,n,sr);y=reference_wave(x,r['chain'],sr);ensure(wavehash(x)==diag['gt_sha'] and wavehash(y)==diag['input_sha'],'Panel source parity mismatch');g=x.to(d);a=y.to(d);z=enc(a);waves={'COPY44':a}
    for arm in ARMS:waves[arm]=nets[arm](a,conditioning(z,arm))
    for arm in ('LRR_NEUTRAL','LRR_PERMUTE'):waves[arm]=nets['LRR'](a,conditioning(z,arm))
    for arm,rec in [('LRR_DONOR',donor),('LRR_MISMATCH',mismatch)]:waves[arm]=nets['LRR'](a,conditioning(enc(a,torch.tensor(rec['z'],device=d,dtype=a.dtype)[None]),'LRR'))
    rows=[];base=float(nm(a,g));
    for arm,p in waves.items():
        ensure(torch.isfinite(p).all().item(),'Nonfinite panel output');err=float(nm(p,g));obs=float(nm(reference_wave(p.cpu(),r['chain'],sr),y));rows.append(dict(case_id=r['case_id'],track=r['track'],op_id=r['op_id'],family=r['family'],regime=r['regime'],method=arm,input_sha=diag['input_sha'],gt_sha=diag['gt_sha'],NMSE=err,MSE=float((p-g).square().mean()),copy_NMSE=base,harm10=(err>1.1*base+5e-7 if r['regime']!='identity' else None),observed_NMSE_privileged=obs,source_code_track=(donor['track'] if arm=='LRR_DONOR' else mismatch['track'] if arm=='LRR_MISMATCH' else r['track']),source_code_op=(donor['op_id'] if arm=='LRR_DONOR' else mismatch['op_id'] if arm=='LRR_MISMATCH' else r['op_id'])))
    return rows

@torch.no_grad()
def m19_predict(x,sr,n,enc,nets,d):
    a=m.resample(x,SR,sr) if sr!=SR else x;L=a.shape[-1];hop=n//2;starts=list(range(0,max(1,L-n+1),hop));end=max(0,L-n)
    if starts[-1]!=end:starts.append(end)
    win=np.maximum(np.hanning(n),1e-3);out={k:np.zeros((2,L),np.float64) for k in EVAL[1:]};den=np.zeros(L,np.float64)
    # 2 windows at a time to constrain T4 memory.
    for j in range(0,len(starts),2):
        ss=starts[j:j+2];w=torch.from_numpy(np.stack([m.fitlen(a[:,s:s+n],n) for s in ss])).to(d);z=enc(w)
        for arm in EVAL[1:]:
            p=nets[arm if arm in ARMS else 'LRR'](w,conditioning(z,arm)).cpu().numpy()
            for s,v in zip(ss,p):l=min(n,L-s);out[arm][:,s:s+l]+=v[:,:l]*win[:l]
        for s in ss:l=min(n,L-s);den[s:s+l]+=win[:l]
    waves={'COPY44':x}
    for arm,p in out.items():
        v=(p/den.clip(1e-12)).astype(np.float32);waves[arm]=m.fitlen(m.resample(v,sr,SR) if sr!=SR else v,x.shape[-1])
    return waves

def read_tracks(cfg):
    tracks,split=load_tracks(cfg,fit=True)
    if cfg['MODE']=='FULL':
        d=m.dataset_dir(cfg,CONTRACT);meta=pd.read_csv(d/'metadata.csv').set_index('track',verify_integrity=True)
        for k in split['calibration']:
            p=d/'ground_truth'/f'{k}.wav';ensure(sha(p)==str(meta.loc[k,'wav_sha256']),'Calibration WAV SHA mismatch');a,s=sf.read(p,dtype='float32',always_2d=True);ensure(s==SR and a.shape==(90*SR,2) and np.isfinite(a).all(),'Calibration WAV shape');tracks[k]=np.ascontiguousarray(a.T)
    print('[CALIBRATION DATA PASS]',len(split['calibration']),'tracks; legacy R64 test excluded from this study',flush=True);return tracks,split

def export_models(st,enc,nets):
    paths={}
    for k,net in [('ENCODER',enc),*nets.items()]:
        p=st.out/f'{k}_weights.pth';state={n:v.detach().cpu() for n,v in net.state_dict().items()}
        if p.exists():
            old=torch.load(p,map_location='cpu',weights_only=True);ensure(old['identity']==st.id and old['method']==k and set(old['model'])==set(state) and all(torch.equal(old['model'][n],v) for n,v in state.items()),'Existing exported weight mismatch')
        else:b.atomic_torch(p,dict(identity=st.id,method=k,model=state))
        paths[p.name]=p
    paths['run_identity.json']=st.idfile;man=dict(schema=SCHEMA,identity=st.id,run_uuid=st.ident['run_uuid'],files={k:sha(p) for k,p in paths.items()});write_json(st.out/'model_manifest.json',man);paths['model_manifest.json']=st.out/'model_manifest.json';z=st.out.parent/(st.out.name+'_'+st.ident['run_uuid'][:8]+'_models.zip')
    # preserve exact bytes if rerun after successful export
    if z.exists():
        with zipfile.ZipFile(z) as q:ensure(set(q.namelist())==set(paths) and all(hashlib.sha256(q.read(k)).hexdigest()==sha(p) for k,p in paths.items()),'Existing model ZIP does not match manifest')
    else:b.zip_atomic(z,paths)
    print('[MODEL EXPORT VERIFIED]',z,flush=True);return z

def finish(st,rows,plan,panelrows,pplan,diag,calrecords,cal,hist,audit):
    def csv(name,records):atomic_bytes(st.out/name,pd.DataFrame(records).to_csv(index=False).encode())
    csv('m19_metrics.csv',rows);csv('panel_metrics.csv',panelrows);write_json(st.out/'m19_plan.json',plan);write_json(st.out/'panel_plan.json',pplan);write_json(st.out/'representation_diagnostics.json',diag);write_json(st.out/'calibration_records.json',calrecords);write_json(st.out/'calibration.json',cal);write_json(st.out/'training_history.json',hist);write_json(st.out/'audit.json',audit)
    names=('run_identity.json','model_manifest.json','m19_metrics.csv','panel_metrics.csv','m19_plan.json','panel_plan.json','representation_diagnostics.json','calibration_records.json','calibration.json','training_history.json','audit.json');files={k:st.out/k for k in names};mark=dict(schema=SCHEMA,status='COMPLETE',identity=st.id,protocol_id=st.pid,job=st.protocol['job'],mode=st.protocol['mode'],m19_rows=len(rows),panel_rows=len(panelrows),files={k:sha(p) for k,p in files.items()});write_json(st.out/'TRACE_C1_COMPLETE.json',mark);files['TRACE_C1_COMPLETE.json']=st.out/'TRACE_C1_COMPLETE.json';z=st.out.parent/(st.out.name+'_'+st.ident['run_uuid'][:8]+'_reports.zip');b.zip_atomic(z,files);st.tick(True);print('[COMPLETE]',z,flush=True);return z

def run(cfg):
    start=time.monotonic();d=device(cfg);full=cfg['MODE']=='FULL';job=int(cfg['JOB_ID']);seed,held=JOBS[job];ensure(int(cfg['SEED'])==seed,'Seed locked to job');sr=SR if full else 4000;block=sr//10;n=sr*4 if full else block*5;w=24 if full else 8;ew=64 if full else 16;es=int(cfg['ENC_UPDATES']) if full else int(cfg['SYNTH_UPDATES']);rs=int(cfg['REST_UPDATES']) if full else int(cfg['SYNTH_UPDATES']);pairs=int(cfg['PAIRS']);allowed=[f for f in FAMILIES if f not in held];ensure(es>0 and rs>0 and pairs>=1,'Invalid training budget');ensure(not full or (es==1200 and rs==1200 and pairs==2),'FULL C1 budget locked; use SYNTHETIC for QA, do not change scientific protocol');can=canaries(sr,block,d);print('[OPERATOR CANARIES PASS]',can,flush=True)
    tracks,split=read_tracks(cfg);plan=plan_for(cfg,split);parity_canary(cfg,tracks,plan);pplan=panel_plan(split['validation'],cfg['MODE']);cplan=calib_plan(split['calibration'],cfg['MODE'],allowed)
    protocol=dict(study=SCHEMA,job=job,mode=cfg['MODE'],seed=seed,heldout=list(held),allowed=allowed,sr=sr,block=block,samples=n,width=w,encoder_width=ew,encoder_updates=es,restorer_updates=rs,pairs=pairs,arms=list(ARMS),m19_methods=list(EVAL),panel_methods=list(PANEL_METHODS),split=split,code=cfg['CODE_ID'],versions=runtime_versions(),device=str(d),gpu=torch.cuda.get_device_name(0) if d.type=='cuda' else 'CPU',plan_sha=digest(plan),panel_sha=digest(pplan),calibration_sha=digest(cplan),m19_ref=M19['source_report_sha256'],panel_reference='numpy_float64_grid_2^-20_nonidentity',probe_eps=.02,probes=4 if full else 2,legacy_test_excluded=True)
    st=Store(cfg,f'TRACE_C1_{cfg["MODE"]}_J{job}',protocol);enc,h=train_encoder(tracks,split,sr,n,block,ew,seed,allowed,d,es,pairs,st,cfg);hist={'ENCODER':h};nets={}
    for arm in ARMS:nets[arm],hist[arm]=train_arm(arm,enc,tracks,split,sr,n,block,w,seed,allowed,d,rs,pairs,st,cfg)
    modelzip=export_models(st,enc,nets);st.tick(True);probes=protocol['probes'];calrecords=[];diag=[]
    for kind,pl,dest in [('cal',cplan,calrecords),('diag',pplan,diag)]:
        for i,r in enumerate(pl):
            key=kind+'_'+r['case_id'];v=st.get(key)
            if v is None:v=probe_case(r,tracks,n,sr,block,enc,d,probes);st.put(key,v)
            dest.append(v)
            if i%50==0 or i+1==len(pl):print('[PROBE]',kind,i+1,len(pl),flush=True)
            st.tick()
    cal=calibration(calrecords);print('[CALIBRATION]',cal['scale'],flush=True);mapping={r['case_id']:r for r in diag};byop=collections.defaultdict(list);bytrack=collections.defaultdict(list)
    for r in diag:byop[r['op_id']].append(r);bytrack[r['track']].append(r)
    panelrows=[]
    for i,r in enumerate(pplan):
        key='panel_'+r['case_id'];v=st.get(key)
        if v is None:
            q=mapping[r['case_id']];op=byop[q['op_id']];tr=bytrack[q['track']];donor=op[(next(j for j,a in enumerate(op) if a['case_id']==q['case_id'])+1)%len(op)];mismatch=tr[(next(j for j,a in enumerate(tr) if a['case_id']==q['case_id'])+1)%len(tr)];v=panel_metrics(r,tracks,n,sr,block,enc,nets,d,q,donor,mismatch);st.put(key,v)
        panelrows.extend(v)
        if i%50==0 or i+1==len(pplan):print('[PANEL]',i+1,len(pplan),flush=True)
        st.tick()
    rows=[]
    for i,r in enumerate(plan):
        key='m19_'+r['case_id'];v=st.get(key)
        if v is None:
            _,_,g,x,gl,xl,_,hashes=case_audio(cfg,tracks,r);waves=m19_predict(x,sr,n,enc,nets,d);v=score_rows(r,waves,g,x,gl,xl,hashes,job);st.put(key,v)
        rows.extend(v)
        if i%25==0 or i+1==len(plan):print('[M19]',i+1,len(plan),flush=True)
        st.tick()
    ensure(len(rows)==len(plan)*len(EVAL) and len(panelrows)==len(pplan)*len(PANEL_METHODS),'Incomplete evaluation');audit=dict(seconds=time.monotonic()-start,model_zip_sha256=sha(modelzip),updates=es+len(ARMS)*rs,encoder_params=sum(p.numel() for p in enc.parameters()),restorer_params=sum(p.numel() for p in nets['LRR'].parameters()),canaries=can,calibration_cases=len(cplan),probe_records=len(diag)*probes,legacy_test_used_in_this_run=False,flow=False,perceptual=False,training_family_exclusion=list(held));return finish(st,rows,plan,panelrows,pplan,diag,calrecords,cal,hist,audit)
