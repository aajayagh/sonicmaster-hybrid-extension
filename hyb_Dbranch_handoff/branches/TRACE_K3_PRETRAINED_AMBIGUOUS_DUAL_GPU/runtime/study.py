"""TRACE-K: two codec workers. K01 inference-only; K2 matched native-latent paired transport.
No task routing, labels or true operator at learned inference. Projection is privileged audit only.
"""
import os,sys,time,json,math,hashlib,collections
from pathlib import Path
import numpy as np,pandas as pd,torch
from torch import nn
from scipy import signal
import trace_b2 as b,physics as p,r64_generator as gen
from common import digest,sha,write_json,read_json,atomic_csv,runtime_versions
from store import Store,ensure
from codec import Codec,rs
HERE=Path(__file__).resolve().parent
SCHEMA='TRACE-K-v1';CODECS=('OOBLECK','KVAE');ARMS=('DIRECT','FLOW');KINDS=('brightness','airiness','compression','clipping','small_room','destereo')
def ah(x):return hashlib.sha256(np.ascontiguousarray(x.detach().cpu().numpy() if torch.is_tensor(x) else x,dtype='<f4').tobytes()).hexdigest()
def data(cfg,sr,fit):
    if cfg['MODE']=='SYNTHETIC':return b.synthetic_data(sr)
    return b.load_data(cfg,read_json(HERE/'reference_contract_b2.json'),sr,validation_only=not fit)
def mplan(split,synth):
    if synth:return [dict(case_id=f'MS_{k}_{kind}',track=k,kind=kind,severity=0 if kind=='clean' else 2,seed=123) for k in split['validation'][:2] for kind in ('clean','clipping')]
    c=read_json(HERE/'m19_contract.json');pl=[r for r in c['plan'] if r['kind']=='clean' or (r['severity']==2 and r['kind'] in KINDS)];ensure(len(pl)==84,'M19 subset mismatch');return pl
def panel(split,synth,sr):
    keys=split['validation'][:2] if synth else split['validation'];specs=p.panel();specs=[v for v in specs if v['name'] in ('identity','mono','clip','bandlimit')] if synth else specs
    return [dict(case_id=k+'_'+v['name'],track=k,kind=v['name'],regime=v['regime'],spec=v,start=(sr if synth else 20*sr)) for k in keys for v in specs]
def panel_pair(tracks,r,sr,synth):
    # Match C1R central two seconds at 20s, with 1s context on both sides. Tile boundaries align.
    n=sr if synth else 2*sr;pad=sr//2 if synth else sr;start=r['start']-pad;g=np.ascontiguousarray(tracks[r['track']][:,start:start+n+2*pad]);ensure(g.shape==(2,n+2*pad),'Panel shape')
    pieces=[g[:,:pad],g[:,pad:pad+n],g[:,pad+n:]];y=np.concatenate([p.forward(torch.from_numpy(np.ascontiguousarray(v)[None]),r['spec'],sr//10,sr)[0].numpy() for v in pieces],axis=-1);return g,np.ascontiguousarray(y),slice(pad,pad+n)
def m19_pair(tracks,r,sr,synth):
    a=tracks[r['track']];n=3*sr if synth else 30*sr;m=sr if synth else 10*sr;g=np.ascontiguousarray(a[:,a.shape[-1]//2-n//2:a.shape[-1]//2+n//2]);cut=slice((n-m)//2,(n+m)//2)
    if synth:y=g.copy() if r['kind']=='clean' else np.clip(g,-.035,.035)
    else:
        y,_=gen.degrade(g,r['kind'],r['severity'],r['seed']);ex=read_json(HERE/'m19_contract.json')['wave_hashes'][r['case_id']];ensure(ah(g[:,cut])==ex['gt_sha'] and ah(y[:,cut])==ex['input_sha'] and ah(rs(y[:,cut],sr,16000))==ex['input16_sha'],'M19 input hash mismatch '+r['case_id'])
    return g,np.ascontiguousarray(y,dtype=np.float32),cut
def nm(a,g):return float(np.mean((np.asarray(a,np.float64)-g)**2)/max(float(np.mean(np.asarray(g,np.float64)**2)),1e-8))
def quality(a,g,y,sr):
    ensure(a.shape==g.shape and np.isfinite(a).all(),'Nonfinite or wrong shape waveform');e=nm(a,g);nfft=min(2048,len(g[0]));_,_,A=signal.stft(a,fs=sr,nperseg=nfft,noverlap=3*nfft//4,boundary=None,padded=False);_,_,G=signal.stft(g,fs=sr,nperseg=nfft,noverlap=3*nfft//4,boundary=None,padded=False);w=np.abs(G)**2;ph=1-np.real(A*np.conj(G))/np.maximum(np.abs(A)*np.abs(G),1e-12)
    side=lambda x:(x[0]-x[1])*.5;mid=lambda x:x.mean(0)
    freq=np.fft.rfftfreq(nfft,1/sr);mask=freq>=min(8000,sr*.35);hf_error=float(np.sum(np.abs((A-G)[:,mask])**2)/max(float(np.sum(np.abs(G[:,mask])**2)),1e-10));return dict(nmse=e,nmse_to_input=nm(a,y),hf_nmse=hf_error,copy_nmse=nm(y,g),harm10=e>1.1*nm(y,g)+1e-6,phase_cos_error=float((w*ph).sum()/max(float(w.sum()),1e-12)),side_nmse=nm(side(a),side(g)),mid_nmse=nm(mid(a),mid(g)),log_spectral_mae=float(np.mean(np.abs(np.log1p(100*np.abs(A))-np.log1p(100*np.abs(G))))),peak=float(np.max(np.abs(a))),correction_nmse=float(np.mean((a-y)**2)/max(float(np.mean(g*g)),1e-8)),sdr_db=-10*math.log10(max(e,1e-12)))
def record(r,cohort,method,v,g,y,sr,codec):
    q=quality(v,g,y,sr);meta={k:r[k] for k in ('case_id','track','kind')};meta.update(cohort=cohort,regime=r.get('regime',str(r.get('severity',''))),codec=codec,method=method,input_sha=ah(y),gt_sha=ah(g),**q)
    if cohort=='C1R':meta.update(p.metrics(torch.from_numpy(v[None]),torch.from_numpy(g[None]),torch.from_numpy(y[None]),r['spec'],sr//10,sr))
    return meta
def project(v,y,r,sr,wrong=False):
    s=p.wrong_gain(r['spec']) if wrong else r['spec'];return p.project(torch.from_numpy(v[None]),torch.from_numpy(y[None]),s,sr//10,sr)[0].numpy()
