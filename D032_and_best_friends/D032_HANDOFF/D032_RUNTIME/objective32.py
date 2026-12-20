"""Differentiable feature groups; fixed weights, no inference-time teacher."""
import torch
from torch.nn import functional as F
from d030_model import spectra,ms
from net31 import targeted
from plan32 import SR
GROUPS=('content','tonal','dynamics','stereo')
# Each tensor [B, seconds, feature]. Reference scale is shared, detached.
def feature(z,scale):
    B,C,T=z.shape;assert C==2 and T%SR==0
    v=(z/scale).reshape(B,2,T//SR,SR).transpose(1,2)
    eps=1e-6
    power=v.square().mean((-1,-2)).clamp_min(eps)
    d=v.diff(dim=-1)
    # Content/transient shape features, not a substitute for waveform fidelity.
    content=torch.stack([v.abs().mean((-1,-2)).clamp_min(eps).log(),d.square().mean((-1,-2)).clamp_min(eps).log(),v.abs().amax((-1,-2)).clamp_min(eps).log()],-1)
    # Exact 1-sec rFFT, 9 bands. Ratio to shared GT RMS; logs give stable scale.
    w=torch.hann_window(SR,device=z.device,dtype=z.dtype)
    p=torch.fft.rfft(v*w,dim=-1).abs().square()/SR**2
    edges=[0,60,120,250,500,1000,2000,4000,8000,SR//2+1]
    tonal=torch.stack([p[...,lo:hi].sum(-1).mean(-1).clamp_min(1e-9).log() for lo,hi in zip(edges,edges[1:])],-1)
    env=v.reshape(B,T//SR,2,100,441).square().mean((2,4)).clamp_min(eps).sqrt().log()
    dynamics=torch.stack([power.log(),env.std(-1,unbiased=False),env.diff(dim=-1).abs().mean(-1),
        v.abs().amax((-1,-2)).clamp_min(eps).log()-.5*power.log(),
        *[(env[...,lag:]-env[...,:-lag]).abs().mean(-1) for lag in (5,20,50)]],-1)
    mid=(v[:,:,0]+v[:,:,1])*.5;side=(v[:,:,0]-v[:,:,1])*.5
    pm=mid.square().mean(-1).clamp_min(eps);ps=side.square().mean(-1).clamp_min(eps)
    corr=(v[:,:,0]*v[:,:,1]).mean(-1)/(v[:,:,0].square().mean(-1)*v[:,:,1].square().mean(-1)).clamp_min(eps**2).sqrt()
    stereo=torch.stack([pm.log(),ps.log(),(ps/pm).log(),corr.clamp(-1,1)],-1)
    return (content,tonal,dynamics,stereo)
def groups(y,g,x,clean,ops,mask):
    # Exact D031_C inherited objective: includes historically detached targeted spectral/phase terms.
    # Do not repair those only in intervention arms; preserve the control. New features above are differentiable.
    s=g.square().mean((1,2),keepdim=True).sqrt().clamp_min(1e-4)
    yn,gn=y/s,g/s
    a=(yn-gn).abs().mean();b=y.new_zeros(())
    for n in (512,1024,2048):
        b=b+.15*(torch.log1p(spectra(yn,n).abs())-torch.log1p(spectra(gn,n).abs())).abs().mean()
    rms=lambda v:v.square().mean((1,2)).add(1e-8).sqrt()
    c=.1*(rms(yn).log()-rms(gn).log()).abs().mean()
    tg=targeted(y,g,x,clean,ops,mask,grouped=True)
    return [a+tg[0],b+tg[1],c+tg[2],tg[3]]
def augmented(ys, y,g,x,sm,clean,target,weight,step,arm):
    if arm not in 'BDE' or bool(clean.item()):return ys
    scale=g.square().mean((1,2),keepdim=True).sqrt().clamp_min(1e-4).detach()
    f=feature(y,scale)
    with torch.no_grad():
        gt=feature(g,scale);inp=feature(x,scale);smf=feature(sm,scale) if sm is not None else None
    ramp=min(1.,(step+1)/300.)
    for j in range(4):
        ey=(f[j]-gt[j]).abs().mean()
        ei=(inp[j]-gt[j]).abs().mean()
        if j==0: # content comparison directly includes waveform discrepancy.
            ey=ey+((y-g)/scale).abs().mean();ei=ei+((x-g)/scale).abs().mean()
        if smf is not None:
            es=(smf[j]-gt[j]).abs().mean()
            if j==0:es=es+((sm-g)/scale).abs().mean()
            best=torch.minimum(ei,es)
        else:best=ei
        # Mask tiny baseline feature errors, rather than magnifying near-zero differences.
        if ei.item()>=.01:
            ys[j]=ys[j]+.05*ramp*F.relu(ey-.95*best).div(ei.clamp_min(.01)).clamp_max(4.)
        if arm=='E' and target is not None:
            w=weight[j];t=target[j];ys[j]=ys[j]+.025*ramp*((f[j]-t).abs()*w).sum()/w.sum().clamp_min(1.)
    return ys
def project(g,order):
    # g: [groups,n_params], globally averaged before projection. Sum keeps baseline scale.
    adjusted=[]
    for i in range(len(g)):
        u=g[i].clone()
        for j in order[i]:
            if i==j:continue
            dot=u.dot(g[j]);u=u-torch.minimum(dot,dot.new_zeros(()))/g[j].dot(g[j]).clamp_min(1e-20)*g[j]
        adjusted.append(u)
    return torch.stack(adjusted).sum(0)
