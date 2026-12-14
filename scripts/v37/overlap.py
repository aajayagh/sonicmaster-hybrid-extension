"""Independent-cohort audit against all 500 C3 crops and all 80 validation references."""
from pathlib import Path
import json,hashlib
import soundfile as sf
import numpy as np
from scipy.signal import resample_poly
from threadpoolctl import threadpool_limits
IN=Path('/kaggle/input')
def single(s):
    p,=IN.rglob(s)
    return p
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def feature(x):
    x=resample_poly(x.mean(1),1,10)
    a=np.lib.stride_tricks.sliding_window_view(x,441)[::220]
    mag=abs(np.fft.rfft(a*np.hanning(441)))[:,3:219].reshape(len(a),36,6).mean(2)
    return np.diff(np.log(np.maximum(mag,1e-6)),axis=0).astype('float32')
def windows(x,size):
    w=np.lib.stride_tricks.sliding_window_view(x,size,axis=0)
    v=np.ascontiguousarray(w.reshape(len(w),-1))
    norm=np.linalg.norm(v,axis=1)[:,None]
    return v/norm.clip(1e-8)
def main():
    meta=single('clean_meta.json')
    cfg=read(Path('protocol_A1.json'))
    assert sha(meta)==cfg['release']['crop_manifest_sha256']
    sources=read(meta)['sources']
    assert len(sources)==500
    refs=single('c3b_references.json')
    paths={name.removesuffix('_clean.flac'):refs.parent/name for name in read(refs)['files'] if name.endswith('_clean.flac')}
    assert len(paths)==80 and set(paths)<=set(sources)
    ref_names=[];ref_matrix=[]
    size=78
    for sid,m in sorted(sources.items()):
        p=meta.parent/('s'+str(m['shard']))/'clean'/(sid+'.npy')
        assert sha(p)==m['sha256']
        audio=np.load(p,allow_pickle=False).astype('float32').T
        assert audio.shape[1]==2
        chunks=windows(feature(audio),size)
        ref_names.append(sid)
        ref_matrix.append(chunks[len(chunks)//2])
        if sid in paths:
            q=paths[sid]
            assert sha(q)==read(refs)['files'][q.name]
            chunks=windows(feature(sf.read(q,dtype='float32')[0]),size)
            for frame in range(0,len(chunks),40):
                ref_names.append(sid)
                ref_matrix.append(chunks[frame])
    ref=np.stack(ref_matrix)
    manifest=single('maestro/manifest.json')
    result=[]
    for row in read(manifest)['rows']:
        p=manifest.parent/(row['source_id']+'.flac')
        assert sha(p)==row['clip_sha256']
        z=windows(feature(sf.read(p,dtype='float32')[0]),size)
        matrix=z@ref.T
        i,j=np.unravel_index(matrix.argmax(),matrix.shape)
        result.append(dict(source=row['source_id'],nearest=ref_names[j],correlation=float(matrix[i,j]),offset=int(i*2200)))
        if len(result)%20==0:print('Fingerprint',len(result),flush=True)
    assert len(result)==110
    out=dict(sources=110,crops=500,full_validation=80,feature='36 bands, log magnitude increments, 78 frames ~3.9 s, search MAESTRO every 2200 samples; C3 crop center and full Val grid every 88000 samples',
        warning='Screen only. Does not cover portions of 420 source tracks outside the 5s crop, alternate versions, pitch changes or time scaling.',
        flags=[r for r in result if r['correlation']>=.80],max_similarity=max(r['correlation'] for r in result),matches=result)
    Path('/kaggle/working/overlap.json').write_text(json.dumps(out,indent=2,allow_nan=False))
if __name__=='__main__':
    with threadpool_limits(2):main()
