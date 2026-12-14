"""Acquire only the licensed impulse responses. No device recordings or model data."""
from scripts.v37.external import RangeFile,OUT,sha
import io,json,zipfile,requests
from pathlib import Path
import numpy as np
import soundfile as sf

def main():
    protocol=json.loads(Path('protocol_ir.json').read_text())
    meta=json.loads(Path('ir_inventory.json').read_text())
    out=OUT/'responses'
    for name in ('mic','real','c5'):(out/name).mkdir(parents=True)
    records=[]
    def save(kind,name,data,original,record):
        path=out/kind/name
        path.write_bytes(data)
        records.append(dict(path=str(path.relative_to(out)),sha256=sha(data),original=original,zenodo=record))
    for archive,kind in [('POLIPHONE.zip','mic'),('DetmoldSRIR_v01.zip','room')]:
        d=meta[archive]
        rec=requests.get('https://zenodo.org/api/records/'+str(d['record']),timeout=40).json()
        entry,=[f for f in rec['files'] if f['key']==archive]
        assert entry['size']==d['bytes'] and entry['checksum']=='md5:'+d['md5'] and rec['metadata']['license']['id']=='cc-by-4.0'
        with zipfile.ZipFile(RangeFile(entry['links']['self'],d['bytes'])) as z:
            if kind=='mic':
                names=sorted(n for n in z.namelist() if '/IRs_devices/' in n and n.endswith('.npy'))
                assert len(names)==20
                for n in names:
                    payload=z.read(n)
                    x=np.load(io.BytesIO(payload),allow_pickle=False)
                    assert x.ndim==1 and np.isfinite(x).all() and np.any(x)
                    save('mic',Path(n).name,payload,n,d['record'])
            else:
                names=sorted((n for n in z.namelist() if n.startswith(('SetA_SingleSources/','SetC_DenseKH_LSOrchestra/')) and '/DummyHead/' in n and n.lower().endswith('.wav')),key=lambda n:(not n.startswith('SetA'),sha(('42|'+n).encode())))
                seen=set()
                for n in names:
                    payload=z.read(n)
                    x,sr=sf.read(io.BytesIO(payload),dtype='float32',always_2d=True)
                    key=sha(x.tobytes())
                    if key in seen or x.shape[1]!=2 or not np.isfinite(x).all() or not np.any(x):continue
                    i=len(seen)
                    seen.add(key)
                    save('real' if i<12 else 'c5',f'ir{i:02d}.wav',payload,n,d['record'])
                    if len(seen)==29:break
                assert len(seen)==29,len(seen)
        print(kind,len(records),flush=True)
    (out/'receipt.json').write_text(json.dumps(dict(protocol=protocol,files=records),indent=2))
if __name__=='__main__':main()
