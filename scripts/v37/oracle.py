"""O3 counterfactual. Diagnostic only, deliberately unavailable to inference code."""
from scripts.v37.worker import *
from scripts.extension import v5_c3d_score as sweep, v5_c3c_probe as probe
from scripts.extension.v5_c3c_harm import write_csv
from scripts.extension.v4_losses import MultiResSTFTLoss
from scripts.extension.v4_models import stft_ms,istft_ms,ms_to_lr,lr_to_ms
from scripts.extension.v4_8_phase_utility import build_band_map_4
from scripts.v37.paired import paired,draw_weights,interval
from scripts.v37.export import gates
from threadpoolctl import threadpool_limits
import torch

def stft(x):return stft_ms(lr_to_ms(x))
def pcm(wave):return probe.roundtrip(np.clip(wave,-1,1),'PCM_16')
def tensor(x):return torch.from_numpy(x.T.copy())[None].cuda()

def local(candidates,target):
    """Order starts at O2. Use a 50 ms raised cosine transition at one-second boundaries."""
    n=len(candidates)
    err=torch.stack([(v-target).abs().sum((0,1)) for v in candidates])
    band=build_band_map_4().cuda()
    t=torch.arange(target.shape[-1],device=err.device)*512/44100
    sec=t.long().clamp(max=29)
    region=band[:,None]*30+sec[None,:]
    loss=torch.zeros(n,120,device=err.device)
    loss.scatter_add_(1,region.flatten()[None].expand(n,-1),err.flatten(1))
    take=loss.argmin(0).view(4,30)
    left=(t-.025).floor().long().clamp(0,29)
    right=(t+.025).floor().long().clamp(0,29)
    alpha=(.5-.5*torch.cos(torch.pi*((t-right+.025)/.05).clamp(0,1)))[None,:]
    a=take[band[:,None],left[None,:]]
    b=take[band[:,None],right[None,:]]
    z=torch.zeros_like(target)
    for i,x in enumerate(candidates):
        z+=x*((a==i)*(1-alpha)+(b==i)*alpha)
    y=ms_to_lr(istft_ms(z,N))
    inconsistency=(stft(y)-z).abs().mean()/z.abs().mean().clamp_min(1e-12)
    return y,int(torch.count_nonzero(take).item()),inconsistency.item()

@torch.inference_mode()
def main():
    start=time.monotonic()
    versions=install()
    gates()
    rows,ref,a0,assets,checks=verify()
    chosen=sorted({r['source_id'] for r in rows})[:16]
    rows=[r for r in rows if r['source_id'] in chosen]
    assert len(rows)==112
    probe.ROOT=reference()
    model,original=sweep.build_model(checks[c3.LEARNED])
    model.controls=None
    model.sweep=model.save_features=False
    loss=MultiResSTFTLoss().cuda()
    records=[];paths={}
    out=OUT/'oracle'
    out.mkdir()
    for i,r in enumerate(rows):
        sid=r['sample_id']
        x,s=read_pair(ref/(sid+'_input.flac'),a0/r['a0_path'],r['input_sha256'],r['a0_sha256'])
        _,waves,_,ola,_=probe.render(model,tensor(x.T),tensor(s.T),original,i==0,True)
        order=['111','A0',*[b for b in sweep.BITS if b!='111']]
        v={a:pcm(waves[a]) if a!='A0' else array(a0/r['a0_path'],N) for a in order}
        clean=tensor(array(ref/(r['source_id']+'_clean.flac'),N))
        raw={a:loss(tensor(v[a]),clean).item() for a in order}
        o2=min(order,key=raw.get)
        z=[stft(tensor(v[k])) for k in [o2,*[a for a in order if a!=o2]]]
        y,n,consistency=local(z,stft(clean))
        trial=pcm(y[0].T.cpu().numpy())
        new=loss(tensor(trial),clean).item()
        accepted=new<raw[o2]
        output=trial if accepted else v[o2]
        records.append(dict(sample_id=sid,source_id=r['source_id'],O2=o2,ola=ola,regions=n,accepted=accepted,
                            stft_inconsistency=consistency,o2=raw[o2],o3=min(new,raw[o2]),trial=new))
        paths[sid]={}
        for arm,val in [('O2',v[o2]),('O3',output)]:
            p=TMP/arm/(sid+'.flac')
            write_audio(p,val)
            assert np.array_equal(array(p),val)
            paths[sid][arm]=p
        if i%10==0:print('O3',i+1,flush=True)
    write_csv(out/'region.csv',records)
    arms=['O2','O3']
    score(rows,ref,paths,arms,assets,out,True)
    ids=[r['sample_id'] for r in rows]
    p=read(out/'pq.json')['scores'];s=read(out/'spectral.json')
    with np.load(reference()/'embeddings.npz',allow_pickle=False) as z:
        loc={sid:i for i,sid in enumerate(z['ids'])}
        clean=z['clean'][[loc[i] for i in ids]]
    with np.load(out/'embeddings.npz',allow_pickle=False) as z:
        assert list(z['ids'])==ids
        sources=[r['source_id'] for r in rows]
        panel=paired(sources,{a:dict(pq=p[a],ssim=[s[i][a]['ssim'] for i in ids],mrstft=[r[a.lower()] for r in records]) for a in arms},
                     clean,{a:z[a] for a in arms},[('O3','O2')])
    w,n,g=draw_weights(sources)
    change=1-(w@np.array([x['o3'] for x in records]))/(w@np.array([x['o2'] for x in records]))
    gain=interval(change,n,g,False)
    contrast=panel['paired_contrasts']['O3_minus_O2']
    ok=gain['estimate']>=.05 and gain['ci95'][0]>0 and contrast['pq']['estimate']>=-.01 and contrast['fad_clap']['estimate']<=.005
    save(out/'result.json',dict(panel=panel,relative_improvement=gain,screen=bool(ok),deployable=False,
            changed_clips=sum(x['accepted'] for x in records),build=read(Path('build.json')),versions=versions,
            elapsed_seconds=time.monotonic()-start))
if __name__=='__main__':
    with threadpool_limits(1):main()
