"""M1 constant intervention sweep on the same aligned S. Never use label-dependent gates."""
from scripts.v37.worker import *
from scripts.v37.export import gates,float_wave,ZipFile
from scripts.extension import v5_c3d_score as sweep
from scripts.extension import v5_c3c_probe as probe
from .transfer import AudioExport
from contextlib import nullcontext
import torch

def main():
    start=time.monotonic()
    torch.set_num_threads(3)
    assert torch.cuda.is_available()
    parity=gates()
    rows,ref,a0,assets,checks=verify()
    probe.ROOT=reference()
    model,original=sweep.build_model(checks[c3.LEARNED])
    model.sweep=True
    model.controls=None
    model.save_features=False
    assert list(sweep.STRENGTHS)==ENV['M1']['r'][1:]
    arms=[f'r{v:g}' for v in sweep.STRENGTHS]
    data={}
    handoff=AudioExport('m1',arms,[row['sample_id'] for row in rows])
    records=read(single('parity0.json'))['records']
    pooled=Path('pool.json').is_file()
    archive=nullcontext(None) if pooled else ZipFile(single('float0.zip'))
    with handoff,torch.inference_mode(),archive as z:
        for i,row in enumerate(rows):
            sid=row['sample_id']
            x,s=read_pair(ref/(sid+'_input.flac'),a0/row['a0_path'],row['input_sha256'],row['a0_sha256'])
            xt,st=(torch.from_numpy(v)[None].cuda() for v in (x,s))
            _,waves,_,ola,_=probe.render(model,xt,st,original,sid in ENV['smoke_ids'],True)
            if pooled:
                # Exact equality of the little-endian FP32 payload is stronger than a numeric tolerance.
                raw=waves['111'].astype('<f4',copy=False).tobytes()
                if hashlib.sha256(raw).hexdigest()!=records[sid][M0]['sha256']:
                    raise ValueError('F111 digest differs from the original GPU render at '+sid)
                diff=0.
            else:
                m0=float_wave(z,records,M0,sid)
                diff=float(abs(waves['111']-m0).max())
            assert diff<=2e-6
            data[sid]=dict(ola=ola,r0_vs_F111=diff,r1_vs_F000=float(abs(waves['r1']-waves['000']).max()),
                r1_vs_S=float(abs(waves['r1']-s.T).max()),r1_vs_A0=float(abs(waves['r1']-array(a0/row['a0_path'],N)).max()))
            for arm in arms:
                handoff.put(arm,sid,waves[arm])
            if (i+1)%40==0:print('M1',i+1,flush=True)
    handoff.finish(dict(parity=parity,checks=data,seconds=time.monotonic()-start,
                        peak_vram=torch.cuda.max_memory_allocated(),torch_version=str(torch.__version__)))
if __name__=='__main__':main()
