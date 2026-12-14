"""Report only. No degradation labels, clean signals or prompt strings reach V5."""
from scripts.v37.worker import *
from scripts.v37.export import gates,envelope
from .transfer import AudioExport
from .blindref import indexed_manifest
import torch

def main():
    start=time.monotonic()
    torch.set_num_threads(3)
    assert torch.cuda.is_available()
    parity=gates()
    k=read(single('env_result.json'))['decision']['kappa']
    assert k in ENV['kappa']
    rows,ref,a0,assets,checks=verify()
    blind,index=indexed_manifest()
    baseline=single('blindref/receipt.json')
    proof=read(baseline)
    assert proof['manifest']==sha(blind) and proof['protocol']==sha(Path('env.json'))
    assert proof['arms']==['A0_blind'] and proof['clips']==560
    model=load_model(checks[c3.LEARNED],M0)
    arms=['M0_blind']+(['EnvA0_blind'] if k>0 else [])
    handoff=AudioExport('blind',arms,[r['sample_id'] for r in rows])
    with handoff,torch.inference_mode():
        for i,r in enumerate(rows):
            sid=r['sample_id']
            b=index[sid]
            assert b['input_sha256']==r['input_sha256'] and b['prompt']==ENV['blind']['prompt']
            a=blind.parent/b['path']
            x,s=read_pair(ref/(sid+'_input.flac'),a,r['input_sha256'],b['sha256'])
            xt,st=(torch.from_numpy(v)[None].cuda() for v in (x,s))
            y,_=model.forward_track(xt,st)
            wave=y[0].T.contiguous().cpu().numpy()
            assert sf.info(a).subtype=='PCM_16'
            handoff.put('M0_blind',sid,wave)
            if k>0:handoff.put('EnvA0_blind',sid,envelope(wave,s.T,k))
            if (i+1)%40==0:print('Blind',i+1,flush=True)
    handoff.finish(dict(kappa=k,parity=parity,baseline=sha(baseline),seconds=time.monotonic()-start,
                        peak_vram=torch.cuda.max_memory_allocated(),torch_version=str(torch.__version__)))
if __name__=='__main__':main()
