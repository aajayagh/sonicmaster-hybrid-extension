"""Fetch only test mixtures and IRs via validated HTTP byte ranges."""
import io, zipfile, hashlib, subprocess, sys, time, json, concurrent.futures
from pathlib import Path
import numpy as np
import soundfile as sf

ROOT = Path(sys.argv[1])
ROOT.mkdir(exist_ok=True, parents=True)
def sha(data):
    return hashlib.sha256(data).hexdigest()

class Remote(io.RawIOBase):
    def __init__(self, record, name, size):
        self.url = f'https://zenodo.org/records/{record}/files/{name}'
        self.size, self.pos = size, 0
        self.cache = {}
    def seekable(self): return True
    def tell(self): return self.pos
    def seek(self,n,w=0):
        self.pos = [0,self.pos,self.size][w]+n
        return self.pos
    def read(self,n=-1):
        start=self.pos
        stop=min(self.size,start+n if n>=0 else self.size)
        if start>=stop:return b''
        if stop-start>32000000:raise ValueError('range too large')
        for i,p in self.cache.items():
            if i<=start and stop<=i+len(p):
                self.pos=stop
                return p[start-i:stop-i]
        end=min(self.size,max(start+131072,stop))
        if start>self.size-262144:start0=self.size-262144
        else:start0=start
        if start0!=start:end=self.size
        span=f'{start0}-{end-1}'
        for retry in range(4):
            result=subprocess.run(['curl','-sSL','--max-time','110','--max-filesize',str(end-start0),'-r',span,'-w','%{http_code}',self.url+'?range='+span],capture_output=True)
            if result.returncode==0 and result.stdout[-3:]==b'206' and len(result.stdout)==end-start0+3:break
            print('retry',self.url,span,result.stdout[-3:],result.stderr[:80],flush=True)
            time.sleep(4*(retry+1))
        else:raise IOError(span)
        self.cache[start0]=result.stdout[:-3]
        return self.read(n)

def musdb():
    return Remote(3338373,'musdb18hq.zip',22656664047)

def sources():
    with zipfile.ZipFile(musdb()) as z:
        items=sorted([x for x in z.infolist() if x.filename.startswith('test/') and x.filename.endswith('/mixture.wav')],key=lambda x:x.filename)
    assert len(items)==50
    def fetch(it):
        i,x=it
        dest=ROOT/'clean'/f'HQ{i:02d}.flac'
        dest.parent.mkdir(exist_ok=True)
        if not dest.exists():
            import struct,zlib
            r=musdb()
            r.seek(x.header_offset)
            blob=r.read(min(11500000,x.compress_size+256))
            assert blob[:4]==b'PK\x03\x04' and x.compress_type==8
            a,b=struct.unpack_from('<HH',blob,26)
            assert blob[30:30+a].decode()==x.filename
            part=zlib.decompressobj(-15).decompress(blob[30+a+b:])
            y,sr=sf.read(io.BytesIO(part),start=15*44100,frames=30*44100,dtype='int16',always_2d=True)
            assert sr==44100 and y.shape==(1323000,2) and np.any(y)
            sf.write(dest,y,sr,subtype='PCM_16')
        y,sr=sf.read(dest,dtype='int16')
        assert sr==44100 and y.shape==(1323000,2)
        print(dest.stem,x.filename,flush=True)
        return dict(source_id=dest.stem,path=x.filename,crc32=f'{x.CRC:08x}',start=15,seconds=30,pcm_sha256=sha(y.astype('<i2').tobytes()))
    with concurrent.futures.ThreadPoolExecutor(3) as ex:
        return list(ex.map(fetch,enumerate(items,1)))

def ir():
    rows=[]
    for rec,name,size in [(13903412,'POLIPHONE.zip',25385529879),(4116247,'DetmoldSRIR_v01.zip',985710535)]:
        with zipfile.ZipFile(Remote(rec,name,size)) as z:
            mic=rec==13903412
            names=sorted(n for n in z.namelist() if '/IRs_devices/' in n and n.endswith('.npy')) if mic else sorted((n for n in z.namelist() if n.startswith(('SetA_SingleSources/','SetC_DenseKH_LSOrchestra/')) and '/DummyHead/' in n and n.lower().endswith('.wav')),key=lambda n:(not n.startswith('SetA'),sha(('42|'+n).encode())))
            count=0
            for n in names:
                v=z.read(n)
                y=np.load(io.BytesIO(v),allow_pickle=False) if mic else sf.read(io.BytesIO(v),always_2d=True)[0]
                if not mic and y.shape[1]!=2:continue
                if not np.isfinite(y).all() or not np.any(y):continue
                if any(i['sha256']==sha(v) for i in rows):continue
                file='mic/'+Path(n).name if mic else f'real/ir{count:02d}.wav'
                (ROOT/file).parent.mkdir(exist_ok=True)
                (ROOT/file).write_bytes(v)
                rows.append(dict(record=rec,path=n,file=file,sha256=sha(v)))
                count+=1
                if not mic and count==12:break
            print(name,count,flush=True)
            assert count==(20 if mic else 12)
    return rows

for key in sys.argv[2:] or ['sources','ir']:
    data={'sources':sources,'ir':ir}[key]()
    expected=Path(__file__).with_name(key+'.json')
    if expected.exists() and json.loads(expected.read_text('utf8'))!=data:raise ValueError(key+' identity mismatch')
    (ROOT/(key+'.json')).write_text(json.dumps(data,indent=2)+'\n','utf8')
