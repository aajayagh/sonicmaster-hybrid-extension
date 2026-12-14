"""C3e crops or the two preregistered replication seeds. No tags enter data loaders."""
import hashlib,json,os,sys,subprocess,time
from pathlib import Path
import numpy as np
import torch
from scripts.extension import v5_c3e_folds as splits, v5_c3e_worker as oof
from scripts.extension import v5_c3c_probe as probe
from scripts.extension.v4_losses import MultiResSTFTLoss
from scripts.extension.v4_models import compute_track_norm
from scripts.extension.v5_c3c_harm import read,digest,write_json
WORK=Path('/kaggle/working')
MOUNT=Path('/kaggle/input')

def fold_split(k):
    sys.argv=['folds','--out',str(WORK),'--seed','42']
    splits.main()
    f=read(WORK/'folds.json')['folds'][k]
    inner=sorted(np.random.default_rng(142+k).choice(f['fit_sources'],size=48,replace=False).tolist())
    return dict(**f,inner_validation_sources=inner,inner_fit_sources=sorted(set(f['fit_sources'])-set(inner)))

def mount(meta,base,groups):
    staging=Path('/kaggle/temp/fit')
    for sub in ('clips','clean'):(staging/sub).mkdir(parents=True)
    parts={}
    for name,sources in groups.items():
        rows=[r for r in meta[name if name=='train_rows' or len(sources)==80 else 'train_rows'] if r['source_id'] in sources]
        assert len(rows)==len(sources)*7 and len({r['sample_id'] for r in rows})==len(rows)
        parts[name]=[{k:r[k] for k in ('sample_id','source_id')} for r in rows]
        for r in rows:
            for clean,kind in [(False,'clips'),(True,'clean')]:
                file,h=oof.crop_path(meta,base,r,clean=clean)
                dst=staging/kind/file.name
                if not dst.exists():
                    oof.verify(file,h)
                    dst.symlink_to(file)
    write_json(staging/'pilot_meta.json',parts)
    return staging

@torch.inference_mode()
def render(ckpt,base,meta,fold):
    # The original 8 s OLA probe cannot index a direct 5 s forward pass.
    saved=torch.load(ckpt,map_location='cpu',weights_only=True)
    cfg=saved['inference_config']
    model=probe.core.V5BlindRouteNet(**{k:cfg[k] for k in ('hop','gate_bias_init','fixed_gamma_one','u_deadzone_lo','u_deadzone_hi')})
    model.load_state_dict(saved['model'],strict=True)
    model.infer_gamma_override=1.
    model.cuda().eval()
    observed={}
    def capture(scope):
        p=scope['f_w']
        s=scope['z_s_c']
        a,b=p.abs(),s.abs()
        dot=((p*s.conj()).real/(a*b).clamp_min(1e-10)).clamp(-1.,1.)
        observed['R0']=[scope['u_loc'].mean().item(),scope['u_eff'].mean().item()]
        observed['R1']=model.utility_net.in_norm(scope['feats']).mean((0,1,2)).tolist()
        observed['R2']=[(a-b).abs().mean().item(),((1-dot)*b).sum().div(b.sum().clamp_min(1e-10)).item(),
                        ((a.square().mean()+1e-12)/(b.square().mean()+1e-12)).log().abs().item()]
    probe.gather=capture
    original,inst=probe.instrument()
    model._decode_blind_route=inst.__get__(model)
    loss=MultiResSTFTLoss().cuda()
    rows=[r for r in meta['train_rows'] if r['source_id'] in fold['held_out_sources']]
    assert len(rows)==588 and len(set(r['sample_id'] for r in rows))==588
    dest=WORK/'clips.jsonl'
    with dest.open('x') as f:
        for i,row in enumerate(rows):
            path,h=oof.crop_path(meta,base,row)
            oof.verify(path,h)
            with np.load(path,allow_pickle=False) as z:
                x,s=[torch.from_numpy(z[n].astype(np.float32))[None].cuda() for n in ('x','s')]
            assert x.shape==s.shape and x.shape[1]==2 and x.shape[-1]<=220500
            observed.clear()
            y,_=model.forward_track(x,s)
            if i==0:
                model._decode_blind_route=original.__get__(model)
                match,_=model.forward_track(x,s)
                assert (y-match).abs().max().item()<=2e-6
                model._decode_blind_route=inst.__get__(model)
            assert len(observed['R1'])==28
            path,h=oof.crop_path(meta,base,row,True)
            oof.verify(path,h)
            c=torch.from_numpy(np.load(path,allow_pickle=False).astype(np.float32))[None].cuda()
            assert c.shape==x.shape
            def risk(v):
                wave=probe.roundtrip(v[0].T.cpu().numpy().clip(-1,1),'PCM_16')
                return loss(torch.from_numpy(wave.T.copy())[None].cuda(),c).item()
            rec=dict(sample_id=row['sample_id'],source_id=row['source_id'],fold=fold['fold'],features=observed,
                     losses={'A0':risk(s),'111':risk(y)})
            print(json.dumps(rec,allow_nan=False),file=f)
    return digest(dest)

def main(k):
    start=time.monotonic()
    assert torch.cuda.is_available()
    torch.set_num_threads(3)
    plan=read(Path('a1.json'))
    release=plan['release']
    src,=MOUNT.rglob('clean_meta.json')
    assert digest(src)==release['crop_manifest_sha256']
    meta=read(src)
    assert meta['split_sha256']==release['split_sha256']
    split=splits.load_split()
    if k in range(5):
        fold=fold_split(k)
        groups={'train_rows':fold['inner_fit_sources'],'val_rows':fold['inner_validation_sources']}
        assert not set(fold['fit_sources']).intersection(split['val_sources'])
        trainers=['radar.py','stage2.py']
        variant='c3e_stage2'
    else:
        assert k in (20261202,20261203)
        groups={'train_rows':split['train_sources'],'val_rows':split['val_sources']}
        info=next(d for d in release['checkpoints'] if d['arm']=='standalone_u')
        radar,=MOUNT.rglob('standalone_u.pt')
        assert digest(radar)==info['sha256']
        d=WORK/'out/v5_stage1_u'
        d.mkdir(parents=True)
        (d/'standalone_u.pt').write_bytes(radar.read_bytes())
        write_json(d/'clean_radar.json',dict(checkpoint_sha256=info['sha256'],n_train=2940,n_val=560,validation_clips=560,
            u_deadzone_lo=.2557595819234848,u_deadzone_hi=.5646280527114867))
        trainers=['stage2.py']
        variant='c4_v3_learned'
    directory=mount(meta,src.parent,groups)
    env={**os.environ,'SC203_PILOT_DIR':str(directory),'SC203_CLEAN_RADAR':'1'}
    for t in trainers:subprocess.run([sys.executable,'-u',t],env=env,check=True)
    ckpt=WORK/'out'/variant/'best.pt'
    saved=torch.load(ckpt,map_location='cpu',weights_only=True)
    assert 6<=saved['epoch']<=20
    status=dict(job=k,split_sha256=meta['split_sha256'],manifest_sha256=digest(src),checkpoint_sha256=digest(ckpt),
        radar=read(WORK/'out/v5_stage1_u/clean_radar.json'),epoch=saved['epoch'],trainers={p:digest(Path(p)) for p in trainers},
        groups={n:splits.source_hash(sorted(v)) for n,v in groups.items()},train_seconds=time.monotonic()-start)
    write_json(WORK/'trained.json',status)
    if k in range(5):status.update(fold=fold,clips=588,output_sha256=render(ckpt,src.parent,meta,fold))
    write_json(WORK/'receipt.json',dict(**status,seconds=time.monotonic()-start))
if __name__=='__main__':main(int(sys.argv[1]))
