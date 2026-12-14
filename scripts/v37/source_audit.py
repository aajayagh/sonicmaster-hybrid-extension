"""Distribution and overlap diagnostics, run without loading models or test data."""
from collections import Counter
from pathlib import Path
import hashlib,json
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly
from scripts.v37.paired import draw_weights,interval
from threadpoolctl import threadpool_limits
from scripts.extension.v5_c3c_harm import write_json

IN=Path('/kaggle/input')
OUT=Path('/kaggle/working')
def path(pattern):
    p,=IN.rglob(pattern)
    return p
def data(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def audio(p):
    y,sr=sf.read(p,frames=1323000,dtype='float32',always_2d=True)
    assert sr==44100 and y.shape==(1323000,2) and np.isfinite(y).all() and np.any(y)
    return y
def fingerprint(y):
    mid=y.mean(axis=1)
    # Chronological energy within logarithmic bands, normalized over time.
    power=np.abs(np.fft.rfft(mid[:1323000].reshape(300,4410)*np.hanning(4410),axis=-1))**2
    x=np.log(np.stack([power[:,l:h].sum(1) for l,h in zip([3,12,30,70,150,300,600,1200],[12,30,70,150,300,600,1200,2000])],axis=1)+1.e-12)
    x-=x.mean(0)
    return x.ravel()/max(np.linalg.norm(x),1e-15)
def measure(rows,clean,inputs):
    store={};vectors=[];values=[];names=set()
    for r in rows:
        src=r['source_id'];sid=r['sample_id']
        if src not in store:
            c=audio(clean(src));store[src]=c
            vectors.append(fingerprint(c));names.add(hashlib.sha256(c.tobytes()).hexdigest())
        c=store[src];a=audio(inputs(sid))
        values.append([10*np.log10((np.mean(a*a)+1e-12)/(np.mean(c*c)+1e-12)),
                       10*np.log10((np.mean((a-c)**2)+1e-12)/(np.mean(c*c)+1e-12)),
                       np.mean(np.abs(a)>=.9999)])
    types=Counter(k for row in rows for k in row['tags'])
    return np.array(values),np.stack(vectors),names,types
def main():
    refs=path('c3b_references.json')
    assert data(refs)==data(Path('refs.json'))
    root=refs.parent
    for k,h in data(refs)['files'].items():assert sha(root/k)==h
    val=[dict(sample_id=r['sample_id'],source_id=r['source_id'],tags=r['degradations_specifics'].split(';')) for r in data(Path('val.json'))['val_manifest.csv']['rows']]
    external=path('corruptions.json')
    gen=[dict(sample_id=r['sample_id'],source_id=r['source_id'],tags=r['degradations']) for r in data(external)['rows']]
    m=path('maestro/manifest.json')
    assert len(val)==560 and len(gen)==420
    a,x,fa,va=measure(val,lambda src:root/(src+'_clean.flac'),lambda sid:root/(sid+'_input.flac'))
    b,y,fb,vb=measure(gen,lambda src:m.parent/(src+'.flac'),lambda sid:external.parent/'inputs'/(sid+'.flac'))
    assert x.shape[0]==80 and y.shape[0]==60
    sim=x@y.T
    d=dict(confirm=420,val=560,source_counts=[60,80],exact_pcm_matches=len(fa&fb),
        max_same_window_correlation=float(sim.max()),same_window_above_095=int((sim>.95).sum()),
        caution='Approximate aligned clip similarity cannot rule out shifted overlap. No test recordings or locked metadata used.',
        severity={},tags={})
    for j,k in enumerate(['delta_rms_db','error_db_relative_to_clean','near_full_scale']):
        d['severity'][k]={key:np.quantile(v[:,j],[.1,.5,.9]).tolist() for key,v in [('val',a),('confirm',b)]}
    for k in sorted(set(va)|set(vb)):
        d['tags'][k]=dict(n_val=va[k],n_confirm=vb[k],val_rate=va[k]/len(val),confirm_rate=vb[k]/len(gen))
    write_json(OUT/'source_stats.json',d)
if __name__=='__main__':
    with threadpool_limits(1):main()
