"""Exact original PCM followed by locked scalar gain; shared local/remote recipe."""
import io,hashlib
import numpy as np
import soundfile as sf
SR=44100
def sha_bytes(x):return hashlib.sha256(x).hexdigest()
def encode(y):
    f=io.BytesIO();sf.write(f,y,SR,format='WAV',subtype='PCM_16');return f.getvalue()
def original(z,branch):
    y=z['sonicmaster'] if branch=='sonicmaster' else .9*z['sonicmaster']+.1*z['input']
    pcm=encode(np.clip(y,-1,1));decoded,sr=sf.read(io.BytesIO(pcm),always_2d=True,dtype='float64')
    assert sr==SR
    return pcm,decoded
def controlled(z,branch,gain):
    pcm,y=original(z,branch);out=y*gain
    assert np.isfinite(out).all() and np.max(np.abs(out))<=.950001
    return pcm,encode(out)
