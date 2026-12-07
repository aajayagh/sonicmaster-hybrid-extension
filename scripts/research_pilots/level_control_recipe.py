"""Shared deterministic signal recipe used locally and embedded in the Kaggle job."""
import io,hashlib
import numpy as np
import soundfile as sf
SR=44100
ARMS=['clean_common','input_common','sm_common','sm_clip_common','clean_target','input_target','vae_target','sm_target']
def load_control_song(sid,lookup,maps):
    c,sr=sf.read(lookup[f'{sid}_clean.wav'],always_2d=True)
    x,rate=sf.read(lookup[f'{sid}_input.wav'],always_2d=True)
    assert sr==rate==SR and c.shape==x.shape
    n=len(c);weight=np.zeros(n);ys={b:np.zeros((n,2)) for b in ['vae','sonicmaster']}
    ms=sorted([m for m in maps if m['source_id']==sid and m['shift']==0],key=lambda m:m['index'])
    for j,m in enumerate(ms):
        with np.load(lookup[f'{sid}_shift0_chunk{m["index"]}.npz']) as z:
            st=m['input_start'];ln=min(m['decoded_frames'],n-st);w=np.ones(ln)
            if j>0:w[:min(10*SR,ln)]=np.linspace(0,1,min(10*SR,ln))
            if j<len(ms)-1:w[-min(10*SR,ln):]*=np.linspace(1,0,min(10*SR,ln))
            for b in ys:ys[b][st:st+ln]+=z[b][:ln]*w[:,None]
            weight[st:st+ln]+=w
    assert (weight>1e-8).all()
    for b in ys:ys[b]=(ys[b]/weight[:,None]).astype('float32').astype('float64')
    return dict(clean=c,input=x,**ys)
def iter_controls(sid,audio,gains):
    for arm in ARMS:
        if arm=='sm_clip_common':yield arm,.25*np.clip(audio['sonicmaster'],-1,1)
        elif arm.endswith('_common'):
            b=arm.removesuffix('_common');b='sonicmaster' if b=='sm' else b
            yield arm,.25*audio[b]
        else:
            b=arm.removesuffix('_target');b='sonicmaster' if b=='sm' else b
            yield arm,gains[sid][b]*audio[b]
def pcm_window(y):
    assert len(y)<=30*SR
    assert np.isfinite(y).all() and abs(y).max()<=.980001
    buf=io.BytesIO()
    sf.write(buf,np.pad(y,((0,30*SR-len(y)),(0,0))),SR,format='WAV',subtype='PCM_16')
    return buf.getvalue()
