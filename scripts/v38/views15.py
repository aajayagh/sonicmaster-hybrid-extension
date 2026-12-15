"""Private GPU: render only the three additional stereo transformations. Never score."""
from contextlib import ExitStack
import hashlib
from pathlib import Path
import shutil
import time
from zipfile import ZIP_STORED, ZipFile

import numpy as np
import torch

from scripts.v37.worker import M0, N, OUT, ENV, c3, install, load_model, read, read_pair, save, sha, single, verify
from scripts.v37.export import gates

VIEWS=('neg','lr','neglr')


def transform(z,name):
    assert name in VIEWS
    if name in ('lr','neglr'):
        z=z.flip(1)
    return -z if name in ('neg','neglr') else z


@torch.inference_mode()
def main():
    started=time.monotonic()
    assert OUT.is_dir() and torch.cuda.is_available()
    binding=read(Path('lock15.json'))
    spec=read(Path('spec15.json'))
    assert binding['role']=='views' and binding['protocol']==sha(Path('spec15.json'))
    assert spec['run_id']=='r15' and tuple(spec['views'])==VIEWS
    assert all(sha(Path(k))==v for k,v in binding['files'].items())
    gates()
    versions=install()
    assert versions==spec['software_gpu']
    rows,ref,a0,_,checkpoints=verify()
    weights=checkpoints[c3.LEARNED]
    assert sha(weights)==spec['model']['checkpoint_sha256']
    model=load_model(weights,M0)
    assert model.infer_gamma_override==1.
    parity=single('parity0.json')
    assert sha(parity)==spec['data']['inputs']['parity0.json']
    original=read(parity)['records']
    ids=[r['sample_id'] for r in rows]
    assert len(ids)==560 and ids==sorted(original)
    assert shutil.disk_usage(OUT).free>len(ids)*len(VIEWS)*N*8+128*1024*1024
    hashes={g:{} for g in VIEWS}
    smoke={}
    start=time.monotonic()
    with ExitStack() as stack:
        files={g:stack.enter_context(ZipFile(OUT/('view15-'+g+'.zip'),'x',ZIP_STORED,
                                               allowZip64=True)) for g in VIEWS}
        for i,row in enumerate(rows):
            sid=row['sample_id']
            x,s=read_pair(ref/(sid+'_input.flac'),a0/row['a0_path'],row['input_sha256'],row['a0_sha256'])
            x,s=(torch.from_numpy(v)[None].cuda() for v in (x,s))
            assert x.shape==s.shape==(1,2,N)
            if sid in ENV['smoke_ids']:
                for z in (x,s):
                    assert all(torch.equal(z,transform(transform(z,g),g)) for g in VIEWS)
                    assert torch.equal(transform(z,'neglr'),transform(transform(z,'neg'),'lr'))
                    assert torch.equal(transform(z,'neglr'),transform(transform(z,'lr'),'neg'))
                smoke[sid]=True
            for g in VIEWS:
                y,_=model.forward_track(transform(x,g),transform(s,g))
                result=transform(y,g)
                assert result.dtype==torch.float32 and result.shape==x.shape and torch.isfinite(result).all()
                wave=result[0].T.contiguous().cpu().numpy()
                raw=wave.astype('<f4',copy=False).tobytes()
                assert len(raw)==N*8 and np.any(wave)
                files[g].writestr(sid+'.f32',raw)
                hashes[g][sid]=hashlib.sha256(raw).hexdigest()
            if (i+1)%40==0:
                print('Views completed',i+1,flush=True)
    assert sorted(smoke)==sorted(ENV['smoke_ids']) and len(smoke)==8
    assert all(list(v)==ids for v in hashes.values())
    assert all(any(hashes[g][k]!=original[k][M0]['sha256'] for k in ids) for g in VIEWS)
    elapsed=time.monotonic()-start
    save(OUT/'views15.json',dict(roles=list(VIEWS),ids=ids,files=hashes,protocol=binding['protocol'],
         checkpoint=sha(weights),smoke=smoke,versions=versions,frames=N,channels=2))
    save(OUT/'proof.json',dict(protocol=binding['protocol'],role='views',revision=binding['revision'],
        build=sha(Path('lock15.json')),index=None,payload=sha(OUT/'views15.json'),
        sources=80,clips=560,additional_passes=3,forward_and_write_seconds=elapsed,
        peak_vram=torch.cuda.max_memory_allocated(),gpu=True,versions=versions,elapsed=time.monotonic()-started))


if __name__=='__main__':
    main()
