"""D029: frozen A1 and V5, inference-only local polar fusion. No GT or label inputs."""
from pathlib import Path
import json
import numpy as np
import torch
import torch.nn.functional as F
from scripts.extension import v4_8_a1_infer_dev_gpu as a
from scripts.extension.v5_core import V5BlindRouteNet
from scripts.extension.blind_router import compute_blind_candidate

METHODS = ['COPY','GT','E0_GENERIC','DSP_ADAPTIVE','D028_EQ_BLEND','D028_EQ_M2','D028_EQ_M2_CTX30',
           'FRIEND_A1','FRIEND_V5','FRIEND_DSP','FRIEND_E1_TIGHT','FRIEND_E1_LOOSE','A1_M2','TEACHER_EQ',
           'COMPLEX50','PARF_MAG','PARF_PHASE','PARF_POLAR','PARF_M2','PARF_WRP_M2']
class Friend:
    def __init__(self, root, device):
        self.device=device
        w=Path(root)/'weights'
        c=torch.load(w/'a1_best.pt',map_location='cpu',weights_only=True)
        cfg=a.checkpoint_inference_config(c,'v4_7c')
        lock=json.loads((Path(root)/'a1_lock.json').read_text())
        assert cfg==lock['run']['config'] and cfg['chunk_sec']==8 and lock['run']['overlap']==.5
        self.a1=a.HybridV4Net('v4_7c',hop=cfg['hop'],gate_bias_init=cfg['gate_bias_init'])
        self.a1.load_state_dict(c['model'],strict=True)
        self.head=a.LocalPhaseUtilityHead()
        self.head.load_state_dict(torch.load(w/'a1_local_head.pt',map_location='cpu',weights_only=True)['state_dict'],strict=True)
        self.bm=a.build_band_map_4(1025,44100).to(device)
        assert self.a1.n_fft==2048 and self.a1.hop==512
        c=torch.load(w/'v5_blind_route_v3.pt',map_location='cpu',weights_only=True)
        cfg=c['inference_config']
        assert cfg.get('hop',512)==512 and cfg.get('chunk_sec',8)==8 and not cfg.get('use_iter_gamma',False)
        self.v5=V5BlindRouteNet(hop=cfg.get('hop',512),gate_bias_init=cfg.get('gate_bias_init',-3.5),
            u_deadzone_lo=cfg['u_deadzone_lo'],u_deadzone_hi=cfg['u_deadzone_hi'],gamma_init_hi=cfg['gamma_init_hi'])
        self.v5.load_state_dict(c['model'],strict=True)
        for m in (self.a1,self.head,self.v5):m.to(device).eval().requires_grad_(False)
    @torch.inference_mode()
    def predict(self,x,s,p):
        # Align only for friend arms. Their original teacher alignment is input-only.
        assert x.shape==s.shape==p.shape and x.shape[0]==2
        s=a.align_teacher_to_input(x,s)
        xt,st,pt=[torch.from_numpy(np.ascontiguousarray(t,np.float32))[None].to(self.device) for t in (x,s,p)]
        logits=[]
        hook=self.head.register_forward_hook(lambda mod,ins,out: logits.append(out.detach().cpu()))
        try: ya,_=a.forward_track_a1_deadzone(self.a1,self.head,self.bm,xt,st,chunk_sec=8,overlap_ratio=.5)
        finally:hook.remove()
        yv,_=self.v5.forward_track(xt,st,chunk_sec=8,overlap_ratio=.5)
        mag,phase,polar=self.polar(pt,st,logits)
        # A0-derived DSP candidate & its two fixed E1 guards (not a final unified solution).
        yd,d=compute_blind_candidate(x.T,s.T,44100)
        assert yd.shape==x.T.shape and np.isfinite(yd).all()
        yd=yd.T.astype(np.float32)
        tight=d['guard_s']<.5 and d['d_kl']<=1.0 and d['d_mod']<=.08
        loose=d['guard_s']<.5 and d['d_kl']<=1.5 and d['d_mod']<=.15
        def arr(t): return t[0].cpu().numpy().astype(np.float32)
        return dict(FRIEND_A1=arr(ya),FRIEND_V5=arr(yv),FRIEND_DSP=yd,
                    FRIEND_E1_TIGHT=yd if tight else s,FRIEND_E1_LOOSE=yd if loose else s,
                    PARF_MAG=arr(mag),PARF_PHASE=arr(phase),PARF_POLAR=arr(polar),
                    COMPLEX50=.5*(p+s)),{k:float(v) for k,v in d.items()} | {'tight':bool(tight),'loose':bool(loose)}
    @torch.inference_mode()
    def polar(self,p,s,logits):
        n=p.shape[-1]; length=8*44100; hop=length//2
        pad=hop if n>length else 0
        pp=F.pad(p,(pad,pad),mode='reflect') if pad else p
        ss=F.pad(s,(pad,pad),mode='reflect') if pad else s
        total=pp.shape[-1]; clen=min(length,total)
        starts=list(range(0,max(1,total-clen+1),hop))
        if starts[-1]+clen<total: starts.append(total-clen)
        assert len(logits)==len(starts),(len(logits),len(starts))
        accum=[torch.zeros_like(pp) for _ in range(3)]
        den=torch.zeros_like(pp[:,:1]); win=torch.hann_window(clen,device=p.device) if pad else torch.ones(clen,device=p.device)
        for i,st in enumerate(starts):
            sl=slice(st,st+clen)
            zp=a.stft_ms(a.lr_to_ms(pp[...,sl]),n_fft=2048,hop=512)
            zs=a.stft_ms(a.lr_to_ms(ss[...,sl]),n_fft=2048,hop=512)
            q=a.upsample_gate_to_stft(torch.sigmoid(logits[i].to(p.device)),zp.shape[-1],self.bm)
            q=((q-.25)/.50).clamp(0,1)
            mp,ms=zp.abs(),zs.abs()
            # Avoid undefined phase at silent bins; no amplification or hard task selection.
            pp_phase=torch.where(mp>1e-8,zp.angle(),zs.angle())
            ss_phase=torch.where(ms>1e-8,zs.angle(),pp_phase)
            delta=torch.atan2(torch.sin(ss_phase-pp_phase),torch.cos(ss_phase-pp_phase))
            pm=mp+.5*q*(ms-mp); ph=pp_phase+q*delta
            for ac,z in zip(accum,(torch.polar(pm,pp_phase),torch.polar(mp,ph),torch.polar(pm,ph))):
                ac[...,sl]+=a.ms_to_lr(a.istft_ms(z,length=clen,n_fft=2048,hop=512))*win
            den[...,sl]+=win
        assert torch.all(den[...,pad:pad+n]>0)
        return tuple((v/den.clamp_min(1e-6))[...,pad:pad+n] for v in accum)
