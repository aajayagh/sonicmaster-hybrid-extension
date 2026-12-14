"""Cache only the fixed PCM16 M0 loss. Neither routing features nor threshold choices are loaded."""
from pathlib import Path
import time
from zipfile import ZipFile

from threadpoolctl import threadpool_limits
import torch

from scripts.extension.v4_losses import MultiResSTFTLoss
from scripts.extension.v5_c3c_probe import roundtrip
from .export import gates, float_wave
from .worker import N,OUT,M0,array,read,save,sha,single,verify


@torch.inference_mode()
def main():
    start=time.monotonic()
    torch.set_num_threads(3)
    gates()
    rows,ref,_,_,_=verify()
    records=read(single('parity0.json'))['records']
    assert sorted(records)==[r['sample_id'] for r in rows]
    loss=MultiResSTFTLoss()
    cases=[]
    with ZipFile(single('float0.zip')) as archive:
        for i,row in enumerate(rows):
            sid=row['sample_id']
            y=float_wave(archive,records,M0,sid)
            pcm=roundtrip(y.clip(-1,1),'PCM_16')
            target=array(ref/(row['source_id']+'_clean.flac'),N)
            v=loss(torch.from_numpy(pcm.T.copy())[None],torch.from_numpy(target.T.copy())[None]).item()
            cases.append(dict(sample_id=sid,source_id=row['source_id'],M0=v))
            if (i+1)%40==0:
                print('PCM16 loss',i+1,flush=True)
    save(OUT/'m0_pcm16_loss.json',dict(cases=cases,clips=len(cases),sources=len({r['source_id'] for r in cases}),
        encoding='PCM16',build=read(Path('build.json')),parity=sha(single('parity0.json')),
        torch_version=str(torch.__version__),seconds=time.monotonic()-start))


if __name__=='__main__':
    with threadpool_limits(1):
        main()
