"""Stage independent licensed performances on a private Kaggle CPU worker. No model."""
from pathlib import Path
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv,io,hashlib,json,math,threading,zipfile
import numpy as np
import requests, soundfile as sf
from scipy.signal import resample_poly
OUT=Path('/kaggle/working')
protocol=json.loads(Path('protocol_external.json').read_text())
def sha(v):return hashlib.sha256(v).hexdigest()

class RangeFile(io.RawIOBase):
    def __init__(self,url,total,etag=None):
        self.url=url
        self.total=total
        self.offset=0
        self.etag=etag
        self.session=requests.Session()
    def seekable(self):return True
    def readable(self):return True
    def tell(self):return self.offset
    def seek(self,offset,whence=0):
        pos=[0,self.offset,self.total][whence]+offset
        if pos<0:raise ValueError('invalid seek')
        self.offset=pos
        return pos
    def read(self,n=-1):
        if n<0:n=self.total-self.offset
        if n<=0:return b''
        end=min(self.offset+n,self.total)
        if end-self.offset>180_000_000:raise ValueError('oversized entry')
        buf=io.BytesIO()
        while self.offset<end:
            stop=min(self.offset+(8<<20),end)-1
            rng=f'{self.offset}-{stop}'
            for attempt in range(3):
                try:
                    params={'v37':rng}
                    if self.etag:params['generation']=protocol['generation']
                    with self.session.get(self.url,params=params,headers={'Range':'bytes='+rng,'Accept-Encoding':'identity'},
                             stream=True,timeout=(20,90)) as resp:
                        if self.etag:assert resp.headers.get('ETag','').strip('"')==self.etag
                        if resp.status_code!=206 or resp.headers.get('Content-Range')!=f'bytes {rng}/{self.total}':
                            raise ValueError(f'range status {resp.status_code}')
                        data=resp.content
                        assert len(data)==stop-self.offset+1
                    break
                except Exception:
                    if attempt==2:raise
            buf.write(data)
            self.offset=stop+1
        return buf.getvalue()

def archive():
    return zipfile.ZipFile(RangeFile(protocol['source']+'.zip',protocol['archive_bytes'],protocol['etag']))
def roster():
    raw=Path('maestro.csv').read_bytes()
    assert sha(raw)==protocol['metadata_sha256']
    rows=csv.DictReader(io.StringIO(raw.decode()))
    seen=set()
    for row in sorted(rows,key=lambda x:sha(('42|'+x['audio_filename']).encode())):
        key=(row['canonical_composer'],row['canonical_title'])
        if row['split']=='train' and 90<=float(row['duration'])<=480 and key not in seen:
            seen.add(key)
            yield row

def convert(z,row):
    name='maestro-v3.0.0/'+row['audio_filename']
    raw=z.read(name)
    a,sr=sf.read(io.BytesIO(raw),dtype='float32',always_2d=True)
    if sr not in [44100,48000] or a.shape[1]!=2 or not np.isfinite(a).all():return None
    if sr!=44100:a=resample_poly(a,147,160,axis=0)
    pos=(len(a)-1323000)//2
    clip=a[pos:pos+1323000]
    if pos<0 or not np.any(clip):return None
    return a,clip,dict(row,member_sha256=sha(raw),source_rate=sr,offset_44k=pos,crc32=z.getinfo(name).CRC)

def main():
    clean=OUT/'maestro'
    clean.mkdir()
    seen=set()
    manifest=[]
    with archive() as z:
        for r in roster():
            result=convert(z,r)
            if result is None:continue
            a,clip,m=result
            key=sha(clip.tobytes())
            if key in seen:continue
            seen.add(key)
            i=len(manifest)
            sid='maestro_'+sha(r['audio_filename'].encode())[:16]
            path=clean/(sid+'.flac')
            sf.write(path,clip,44100,subtype='PCM_16')
            if i<10:
                long=clean/(sid+'_full.flac')
                sf.write(long,a,44100,subtype='PCM_16')
                m.update(long_sha256=sha(long.read_bytes()),long_frames=len(a))
            manifest.append(dict(**m,source_id=sid,role='confirm' if i<60 else 'C5',clip_sha256=sha(path.read_bytes()),
                clip_frames=len(clip),above_full_scale=int((np.abs(clip)>1).sum())))
            if (i+1)%5==0:print('Staged',i+1,'/110',flush=True)
            if len(manifest)==110:break
    assert len(manifest)==len({r['member_sha256'] for r in manifest})==110
    (clean/'manifest.json').write_text(json.dumps(dict(protocol=protocol,rows=manifest),indent=2))
if __name__=='__main__':main()
