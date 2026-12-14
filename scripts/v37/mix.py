"""M1 constant intervention sweep on the same aligned S. Never use label-dependent gates."""
from scripts.v37.worker import *
from scripts.v37.export import gates,float_wave,ZipFile
from scripts.extension import v5_c3d_score as sweep
from scripts.extension import v5_c3c_probe as probe
import torch

def main():
    start=time.monotonic()
    versions=install()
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
    paths={}
    records=read(single('parity0.json'))['records']
    with torch.inference_mode(),ZipFile(single('float0.zip')) as z:
        for i,row in enumerate(rows):
            sid=row['sample_id']
            x,s=read_pair(ref/(sid+'_input.flac'),a0/row['a0_path'],row['input_sha256'],row['a0_sha256'])
            xt,st=(torch.from_numpy(v)[None].cuda() for v in (x,s))
            _,waves,_,ola,_=probe.render(model,xt,st,original,sid in ENV['smoke_ids'],True)
            m0=float_wave(z,records,M0,sid)
            diff=float(abs(waves['111']-m0).max())
            assert diff<=2e-6
            data[sid]=dict(ola=ola,r0_vs_F111=diff,r1_vs_F000=float(abs(waves['r1']-waves['000']).max()),
                r1_vs_S=float(abs(waves['r1']-s.T).max()),r1_vs_A0=float(abs(waves['r1']-array(a0/row['a0_path'],N)).max()))
            paths[sid]={}
            for arm in arms:
                p=TMP/arm/(sid+'.flac')
                wave24(p,waves[arm])
                paths[sid][arm]=p
            if i%40==0:print('M1',i+1,flush=True)
    out=OUT/'mix'
    out.mkdir()
    score(rows,ref,paths,arms,assets,out,True)
    save(out/'receipt.json',dict(versions=versions,parity=parity,checks=data,build=read(Path('build.json')),
        seconds=time.monotonic()-start,peak_vram=torch.cuda.max_memory_allocated(),arms=arms,
        scores={p.name:sha(p) for p in out.iterdir() if p.is_file()}))
if __name__=='__main__':main()
