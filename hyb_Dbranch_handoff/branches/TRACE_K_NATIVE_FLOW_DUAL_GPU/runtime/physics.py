"""C1R mechanism benchmark. Explicit, restricted operators, NOT M19, NOT blind inference."""
import math, functools
import numpy as np
import torch
from torch import nn
import torch.nn.functional as F
EDGES=(0,.015,.055,.15,.32,.60,1.00001)
SCHEMA='TRACE-C1R-v1'
ARMS=('ORACLE_DIST','ORACLE_LRR')
# Operator parameters fixed in physical units, independent of GT amplitude.
def linear(name, regime='id', gain=1., side=1., cutoff=1., tilt=0., delay=0.):
    return dict(name=name,regime=regime,kind='linear',gain=float(gain),side=float(side),cutoff=float(cutoff),tilt=float(tilt),delay=float(delay))
def clipped(name,regime='id',pre=1.,post=1.,threshold=.12):
    return dict(name=name,regime=regime,kind='clip',pre=float(pre),post=float(post),threshold=float(threshold))
def panel():
    return [linear('identity','identity'),linear('gain_atten',gain=.5),linear('gain_boost',gain=1.4),linear('gain_severe','severity',gain=.12),linear('eq_tilt',tilt=-9),linear('eq_severe','severity',tilt=18),linear('narrow',side=.4),linear('mono',side=0),linear('swap',side=-1),linear('delay',delay=.004),linear('delay_param','parameter',delay=.017),linear('bandlimit',cutoff=.45),linear('bandlimit_severe','severity',cutoff=.09),linear('gain_band','composition',gain=.6,cutoff=.35),linear('side_band','composition',side=0,cutoff=.35),linear('delay_band','composition',delay=.006,cutoff=.45),clipped('clip'),clipped('clip_severe','severity',threshold=.035),clipped('gain_then_clip','composition',pre=1.5,threshold=.12),clipped('clip_then_gain','reverse_order',post=1.5,threshold=.12)]
def train_spec(r,k):
    # A balanced mechanism pilot: include exact rank deficiency in training. Extreme validation parameters held apart.
    u=lambda a,b:float(r.uniform(a,b))
    m=k%12
    if m==0:return linear('train_identity','identity')
    if m==1:return linear('train_gain',gain=u(.3,1.5))
    if m==2:return linear('train_eq',tilt=u(-12,12))
    if m==3:return linear('train_width',side=u(.25,.9))
    if m==4:return linear('train_mono',side=0)
    if m==5:return linear('train_swap',side=-1)
    if m==6:return linear('train_delay',delay=u(.001,.009))
    if m==7:return linear('train_band',cutoff=u(.25,.8))
    if m==8:return linear('train_gain_band',gain=u(.4,1.3),cutoff=u(.3,.8))
    if m==9:return clipped('train_clip',threshold=u(.06,.25))
    if m==10:return clipped('train_preclip',pre=u(.7,1.6),threshold=u(.08,.25))
    return clipped('train_postclip',post=u(.7,1.6),threshold=u(.08,.25))
def ms(x):return torch.stack(((x[:,0]+x[:,1])*2**-.5,(x[:,0]-x[:,1])*2**-.5),1)
def tile(x,b):return x.reshape(len(x),2,-1,b)
def ft(x,b):return torch.fft.rfft(tile(ms(x),b),norm='ortho')
def ift(z,b):return ms(torch.fft.irfft(z,n=b,norm='ortho').reshape(len(z),2,-1))
def H(s,b,sr,dev):
    f=torch.linspace(0,1,b//2+1,device=dev);m=(f<=s['cutoff']).float();g=s['gain']*torch.pow(10.,s['tilt']*(f-.5)/20)*m
    delay=round(s['delay']*sr);phase=torch.exp((-2j*math.pi*delay/b)*torch.arange(len(f),device=dev));phase[0]=1
    if b%2==0:phase[-1]=float((-1)**delay)
    return torch.stack([g*phase,g*phase*s['side']],0)[None,:,None,:]
def forward(x,s,b,sr):
    if s['kind']=='linear':
        if s['gain']==s['side']==s['cutoff']==1. and s['tilt']==s['delay']==0.:return x.clone()
        return ift(ft(x,b)*H(s,b,sr,x.device),b)
    return s['post']*(s['pre']*x).clamp(-s['threshold'],s['threshold'])
def project(v,y,s,b,sr):
    # Orthogonal Euclidean projection for these restricted, noiseless operators.
    if s['kind']=='linear':
        h=H(s,b,sr,v.device);m=h.abs()>1e-7;h_safe=torch.where(m,h,torch.ones_like(h));return ift(torch.where(m,ft(y,b)/h_safe,ft(v,b)),b)
    bound=s['threshold']/s['pre'];z=y/(s['pre']*s['post']);sat=torch.as_tensor(s['threshold'],dtype=y.dtype,device=y.device)*s['post']
    return torch.where(y>=sat,torch.maximum(v,torch.full_like(v,bound)),torch.where(y<=-sat,torch.minimum(v,torch.full_like(v,-bound)),z))
def wrong_gain(s):
    q=dict(s)
    if s['kind']=='linear':q['gain']*=1.2
    else:q['pre']*=1.2
    return q
@functools.lru_cache(maxsize=8)
def bands(b):
    f=np.linspace(0,1,b//2+1);return [(int(v[0]),int(v[-1])+1) for a,c in zip(EDGES[:-1],EDGES[1:]) for v in [np.flatnonzero((f>=a)&(f<c))]]
def bandpower(z,b):
    return torch.stack([z[...,a:c].abs().square().mean(-1) for a,c in bands(b)],-1).permute(0,1,3,2).reshape(len(z),12,-1)
@functools.lru_cache(maxsize=8)
def probes(b):
    # A fixed real band-limited direction in each of 12 M/S bands, RMS normalized.
    r=np.random.default_rng(88123);out=[]
    for j in range(12):
        z=np.fft.rfft(r.normal(size=b));a,c=bands(b)[j%6];mask=np.zeros_like(z);mask[a:c]=z[a:c];u=np.fft.irfft(mask,n=b);u=u/max(np.sqrt(np.mean(u*u)),1e-12);u=u.astype('float32')*2**-.5;out.append(np.stack((u,u if j<6 else -u)))
    return np.stack(out)
@torch.no_grad()
def oracle_maps(g,y,s,b,sr):
    # GT-derived distortion in BOTH arms: privileged, not blind. Every tile receives a probe.
    dist=torch.log1p((bandpower(ft(y-g,b),b)/(bandpower(ft(g,b),b)+1e-6)).sqrt()).clamp(0,5)
    p=torch.as_tensor(probes(b),device=g.device)
    if s['kind']=='linear':
        q=ft(p,b);r=ift(q*H(s,b,sr,g.device),b);rat=r.square().sum((1,2))/p.square().sum((1,2));obs=(.5*rat.clamp_min(math.exp(-14)).log()).clamp(-7,3)[None,:,None].expand(len(g),-1,g.shape[-1]//b)
    else:
        # Central differences for each independent tile and each direction, including saturation.
        # Loop directions to keep VRAM bounded. Each evaluation uses the identical fixed absolute threshold.
        a=tile(g,b);eps=.02*g.square().mean((1,2)).sqrt().clamp_min(.001);vals=[]
        for j in range(12):
            d=p[j][None,:,None,:]*eps[:,None,None,None];plus=(s['pre']*(a+d)).clamp(-s['threshold'],s['threshold'])*s['post'];minus=(s['pre']*(a-d)).clamp(-s['threshold'],s['threshold'])*s['post'];rat=(plus-minus).square().sum((1,3))/(4*d.square().sum((1,3)).clamp_min(1e-15));vals.append((.5*rat.clamp_min(math.exp(-14)).log()).clamp(-7,3))
        obs=torch.stack(vals,1)
    return dist,obs

def conditioning(dist,obs,arm):
    if arm in ('ORACLE_DIST','NEUTRAL'):obs=torch.zeros_like(obs)
    elif arm=='PERMUTE':obs=torch.roll(obs,(6,max(1,obs.shape[-1]//2)),(1,2))
    return torch.cat((dist/5,obs/7),1)
def nm(a,g):return (a-g).square().mean((1,2))/g.square().mean((1,2)).clamp_min(1e-8)
class Restorer(nn.Module):
    """Matched arms; direct time-aligned conditioning at entry, middle and decoder. No route/gate."""
    def __init__(self,w=24):
        super().__init__();self.e0=nn.Conv1d(16+24,w,7,padding=3);self.e1=nn.Conv1d(w,2*w,9,4,4);self.e2=nn.Conv1d(2*w,3*w,9,4,4);self.c=nn.Conv1d(24,3*w,1);self.blocks=nn.ModuleList(nn.Conv1d(3*w,3*w,3,padding=k,dilation=k) for k in (1,2,4,8,16,32));self.u1=nn.Conv1d(5*w,2*w,5,padding=2);self.u0=nn.Conv1d(3*w+24,w,5,padding=2);self.last=nn.Conv1d(w,16,7,padding=3);nn.init.normal_(self.last.weight,std=.002);nn.init.zeros_(self.last.bias)
    def forward(self,y,c):
        n=y.shape[-1];p=F.pad(y,(0,(-n)%8));B,_,L=p.shape;q=p.reshape(B,2,L//8,8).permute(0,1,3,2).reshape(B,16,L//8);at=lambda h:F.interpolate(c,size=h.shape[-1],mode='nearest');a=F.silu(self.e0(torch.cat((q,at(q)),1)));b=F.silu(self.e1(a));h=F.silu(self.e2(b));h=h+self.c(at(h))
        for layer in self.blocks:h=h+.35*F.silu(layer(h))
        h=F.silu(self.u1(torch.cat((F.interpolate(h,size=b.shape[-1],mode='linear',align_corners=False),b),1)));h=F.silu(self.u0(torch.cat((F.interpolate(h,size=a.shape[-1],mode='linear',align_corners=False),a,at(a)),1)));delta=self.last(h).reshape(B,2,8,L//8).permute(0,1,3,2).reshape(B,2,L)[...,:n];return y+delta

def loss(v,g,b):
    # Same objective in both arms. No harm guard or per-task selection, so excessive conservatism is not explicitly rewarded.
    z=torch.log1p(nm(v,g)).mean()
    for k in (8,32):z=z+.15*torch.log1p(nm(F.avg_pool1d(v,k),F.avg_pool1d(g,k))).mean()
    return z+.1*(torch.log1p(ft(v,b).abs()*10)-torch.log1p(ft(g,b).abs()*10)).abs().mean()
@torch.no_grad()
def metrics(v,g,y,s,b,sr):
    den=g.square().mean().clamp_min(1e-8);err=v-g
    if s['kind']=='linear':
        h=H(s,b,sr,v.device);mask=h.abs()>1e-7;z=ft(err,b);e0=ift(z*mask,b);e1=ift(z*(~mask),b);amb=ift(ft(g,b)*(~mask),b)
    else:
        sat=y.abs()>=torch.as_tensor(s['threshold'],dtype=y.dtype,device=y.device)*s['post'];e0=err*(~sat);e1=err*sat;amb=g*sat
    ve=float(err.square().mean()/den);ob=float(e0.square().mean()/den);am=float(e1.square().mean()/den)
    if abs(ve-ob-am)>max(3e-5,ve*1e-4):raise RuntimeError('Error decomposition failed')
    return dict(nmse=ve,observed_nmse=ob,ambiguous_nmse=am,ambiguous_reference_energy=float(amb.square().mean()/den),measurement_nmse=float(nm(forward(v,s,b,sr),y).mean()),log_spectral_mae=float((torch.log1p(ft(v,b).abs()*10)-torch.log1p(ft(g,b).abs()*10)).abs().mean()),peak=float(v.abs().max()),correction_nmse=float((v-y).square().mean()/den))

def math_audit(sr=8000):
    # Independent numerical checks, synthetic signals only.
    b=sr//10;g=torch.from_numpy(np.random.default_rng(913).normal(0,.12,size=(1,2,b*4)).astype('float32'));v=torch.from_numpy(np.random.default_rng(914).normal(0,.1,size=g.shape).astype('float32'));rows=[]
    for s in panel():
        y=forward(g,s,b,sr);p=project(v,y,s,b,sr);mn=project(torch.zeros_like(v),y,s,b,sr);p2=project(p,y,s,b,sr);wp=project(v,y,wrong_gain(s),b,sr);m=metrics(p,g,y,s,b,sr);base=metrics(v,g,y,s,b,sr)
        assert m['measurement_nmse']<1e-7, (s,m)
        assert float(nm(p2,p))<1e-7
        assert m['nmse']<=base['nmse']+1e-5
        rows.append(dict(operator=s['name'],raw_nmse=base['nmse'],projected_nmse=m['nmse'],minnorm_nmse=float(nm(mn,g)),measurement_nmse=m['measurement_nmse'],wrong_gain_nmse=float(nm(wp,g)),wrong_gain_true_measurement_nmse=float(nm(forward(wp,s,b,sr),y)),ambiguous_reference_energy=m['ambiguous_reference_energy']))
    a=linear('id');s=linear('swap',side=-1);y1=forward(g,a,b,sr);y2=forward(g,s,b,sr);_,o1=oracle_maps(g,y1,a,b,sr);_,o2=oracle_maps(g,y2,s,b,sr);assert float((o1-o2).abs().max())<1e-5 and float(nm(y2,y1))>.01
    ga=linear('half',gain=.5);assert float((forward(g*2,ga,b,sr)-g).abs().max())<2e-6
    mo=linear('mono',side=0);side=ms(torch.stack((torch.zeros_like(g[:,0]),g[:,0]),1));assert float((forward(g+side,mo,b,sr)-forward(g,mo,b,sr)).abs().max())<2e-6
    return rows,dict(swap_obs_maxdiff=float((o1-o2).abs().max()),swap_wave_nmse=float(nm(y2,y1)),gain_ambiguity_maxdiff=float((forward(g*2,ga,b,sr)-g).abs().max()),mono_collision_maxdiff=float((forward(g+side,mo,b,sr)-forward(g,mo,b,sr)).abs().max()),scope='synthetic mathematical canary, not Restoration64 result')
