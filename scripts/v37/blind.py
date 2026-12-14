"""Report only. No degradation labels, clean signals or prompt strings reach V5."""
from scripts.v37.worker import *
from scripts.v37.export import gates,envelope
import torch

def main():
    versions=install()
    parity=gates()
    k=read(single('env_result.json'))['decision']['kappa']
    assert k in ENV['kappa']
    rows,ref,a0,assets,checks=verify()
    blind,=[p for p in IN.rglob('a0_manifest.csv') if sha(p)==read(Path('blind_lock.json'))['manifest_sha256']]
    index={r['sample_id']:r for r in csv.DictReader(blind.open())}
    model=load_model(checks[c3.LEARNED],M0)
    arms=['A0_blind','M0_blind']+(['EnvA0_blind'] if k>0 else [])
    paths={}
    with torch.inference_mode():
        for i,r in enumerate(rows):
            sid=r['sample_id']
            b=index[sid]
            assert b['input_sha256']==r['input_sha256'] and b['prompt']==ENV['blind']['prompt']
            a=blind.parent/b['path']
            x,s=read_pair(ref/(sid+'_input.flac'),a,r['input_sha256'],b['sha256'])
            xt,st=(torch.from_numpy(v)[None].cuda() for v in (x,s))
            y,_=model.forward_track(xt,st)
            wave=y[0].T.contiguous().cpu().numpy()
            paths[sid]={'A0_blind':a}
            assert sf.info(a).subtype=='PCM_16'
            for name in arms[1:]:
                p=TMP/name/(sid+'.flac')
                wave24(p,wave if name=='M0_blind' else envelope(wave,s.T,k))
                paths[sid][name]=p
            if i%40==0:print('Blind',i+1,flush=True)
    out=OUT/'blind'
    score(rows,ref,paths,arms,assets,out,True)
    save(out/'receipt.json',dict(versions=versions,kappa=k,arms=arms,parity=parity,build=read(Path('build.json')),
        scores={p.name:sha(p) for p in out.iterdir() if p.is_file()}))
if __name__=='__main__':main()
