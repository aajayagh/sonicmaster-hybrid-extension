"""One frozen method at a time. Only the independent and Medley source allowlists are supported."""
from scripts.v37.worker import *
from scripts.v37.export import envelope
from scripts.v37.paired import PooledFAD
from scripts.v37.roster import ordered, fingerprint, require
from threadpoolctl import threadpool_limits
import torch

def candidate():
    lock=read(Path('candidate.json'))
    assert lock['seed']==20261201 and lock['kappa'] in (0,.5,1) and lock['arm'] in c3.CANDIDATES
    assert lock['kappa']==0 or lock['arm']==M0
    return lock

def models(lock):
    receipt=single('verified.json')
    assert read(receipt)==P['release']
    paths={}
    for m in P['release']['checkpoints']:
        f=receipt.parent/m['path']
        assert sha(f)==m['sha256']
        paths[m['arm']]=f
    arm=lock['arm']
    ckpt=paths[c3.LEARNED if arm==M0 else arm]
    assert sha(ckpt)==lock['checkpoint_sha256']
    assets=single('v36_scorers.json').parent
    for name,digest in P['scorers'].items():assert sha(assets/name)==digest
    return load_model(ckpt,arm),load_model(paths[BASE],BASE),assets

@torch.inference_mode()
def infer(model,base,x,s,k):
    xt=torch.from_numpy(x.T.copy())[None].cuda()
    aligned=align_teacher_to_input(x.T.copy(),s.T.copy(),max_lag=512).copy()
    st=torch.from_numpy(aligned)[None].cuda()
    y,diag=model.forward_track(xt,st)
    b,_=base.forward_track(xt,st)
    output=envelope(y[0].T.contiguous().cpu().numpy(),aligned.T,k)
    # Preserve the exact operation order used by render.py for the Base-CTF reference.
    rs=torch.sqrt(st.square().mean()+1e-12)
    rb=torch.sqrt(b.square().mean()+1e-12)
    if rs>1e-6 and rb>1e-6:
        b=b*rs/rb
    return output,b[0].T.contiguous().cpu().numpy(),diag

def independent(which):
    cohort=single('corruptions.json')
    f=cohort if which=='independent' else cohort.with_name('c5.json')
    assert which in ('independent','c5')
    receipt=single('teacher/receipt.json')
    pin=read(Path('build.json'))['pinned_inputs']
    require(sha(receipt)==pin['teacher'], 'Teacher receipt drift')
    info=read(receipt)
    assert sha(f)==info['inputs'][f.name]
    index={r['sample_id']:r for r in info['rows']}
    manifest=single('maestro/manifest.json')
    require(sha(manifest)==pin['maestro'], 'Independent clean manifest changed')
    clean={r['source_id']:r for r in read(manifest)['rows']}
    kind='inputs' if which=='independent' else 'c5'
    assert len(index)==470 and len(clean)==110
    for r in read(f)['rows']:
        sid,src=r['sample_id'],r['source_id']
        assert src in clean and clean[src]['role']==('confirm' if which=='independent' else 'C5')
        assert r['input_sha256']==index[sid]['input_sha256'] and kind==index[sid]['kind']
        yield r,f.parent/kind/(sid+'.flac'),manifest.parent/(src+'.flac'),receipt.parent/(sid+'.flac'),(
                r['input_sha256'],clean[src]['clip_sha256'],index[sid]['sha256'])

def medley():
    f=single('medley/manifest.json')
    assert sha(f)==sha(Path('artifacts/v36/medley/sample_manifest.json'))
    index={r['sample_id']:r['arms']['A0'] for s in (0,1) for r in read(Path(f'artifacts/v36/medley/infer_s{s}.json'))['rows']}
    for r in read(f):
        sid,src=r['sample_id'],r['source_id']
        yield r,f.parent/'input'/(sid+'.wav'),f.parent/'clean'/(src+'.wav'),single('medley_infer/A0/'+sid+'.flac'),(
            r['sha256']['input'],r['sha256']['clean'],index[sid]['sha256'])

def preflight(which):
    assert which in ('independent','c5','medley')
    lock=candidate()
    build=read(Path('build.json'))
    require(build['stage']==which and build['candidate']==sha(Path('candidate.json')), 'Candidate or stage changed')
    require(all(sha(Path(path))==h for path,h in build['files'].items()), 'Unexpected evaluation code')
    require(sha(Path('SonicMaster/evaluation/evaluate_control_multiple_degs_mass.py'))==P['evaluator'], 'Evaluator drift')
    current=ordered(which, medley() if which=='medley' else independent(which), key=lambda x:x[0])
    identity=fingerprint([x[0] for x in current])
    require(identity==build['pinned_inputs']['ordered_ids'], 'Cohort differs from preflight')
    # Validate the complete binding before starting the single evaluation pass.
    verified={}
    for r,xp,cp,sp,hashes in current:
        for path,expected in zip((xp,cp,sp),hashes,strict=True):
            if path not in verified:
                info=sf.info(path)
                require(info.channels==2 and info.samplerate==44100 and info.frames>=N, 'Invalid audio extent')
                verified[path]=sha(path)
            require(verified[path]==expected, 'Preflight hash mismatch for '+r['sample_id'])
    print('Verified full input cohort',which,len(current),flush=True)
    return lock,build,current,identity


def main(which):
    require(which in ('c5','medley'),'Independent evaluation has a single dedicated entry point')
    versions=install()
    lock,build,current,identity=preflight(which)
    model,base,assets=models(lock)
    phase=[]
    if which=='c5':
        from scripts.extension import v5_c3c_probe as probe
        def audit(scope):
            amp=scope['u_mix'].abs()
            u=scope['u_eff']
            phase.append((int((amp<.2).sum()),amp.numel(),int((u==0).sum()),int((u==1).sum()),u.numel()))
        probe.gather=audit
        _,instrument=probe.instrument()
        model._decode_blind_route=instrument.__get__(model)
    start=time.monotonic()
    rows=[];files={};diagnostics=[]
    arms=['input','A0',BASE,'candidate']
    track=TMP/'reference'
    track.mkdir(parents=True,exist_ok=True)
    for r,xp,cp,sp,hashes in current:
        sid,src=r['sample_id'],r['source_id']
        x,s=array(xp,N),array(sp,N)
        phase.clear()
        y,b,d=infer(model,base,x,s,lock['kappa'])
        rec={'input':xp,'A0':sp,BASE:TMP/BASE/(sid+'.flac'),'candidate':TMP/'candidate'/(sid+'.flac')}
        wave24(rec[BASE],b)
        wave24(rec['candidate'],y)
        (track/(sid+'_input.flac')).symlink_to(xp)
        c=track/(src+'_clean.flac')
        if not c.exists():c.symlink_to(cp)
        else:assert c.resolve()==cp.resolve()
        rows.append(dict(sample_id=sid,source_id=src,frames=N,degradations=r['degradations']))
        files[sid]=rec
        diagnostics.append(dict(id=sid,u_eff_mean=d['u_eff_mean'],sha256=sha(rec['candidate'])))
        if phase:
            cancel,count,zero,one,n=np.sum(phase,axis=0)
            diagnostics[-1].update(phasor_below_02=float(cancel/count),gate_zero=float(zero/n),gate_one=float(one/n),
                                   definition='decoder chunk cells, includes overlap and padding')
        if len(rows)%20==0:print(which,len(rows),flush=True)
    count={'c5':(50,50),'medley':(2,16)}[which]
    assert (len(set(r['source_id'] for r in rows)),len(rows))==count and len(files)==len(rows)
    if which=='c5':
        require(all('phasor_below_02' in d for d in diagnostics),'Missing phase telemetry')
    out=OUT/which
    score(rows,track,files,arms,assets,out,False)
    items=listing(rows,track,files)
    emb=c3.embed(items,assets,arms,include_clean=True)
    ids=[r['sample_id'] for r in rows]
    np.savez_compressed(out/'embeddings.npz',ids=ids,**emb)
    from scripts.v37.summary import panel
    values=panel(out,ids,arms,True)
    result=dict(cohort=which,candidate=lock,versions=versions,build=build,ordered_ids=identity,sources=count[0],
                clips=count[1],diagnostics=diagnostics)
    result['systems']={}
    for arm,v in values.items():
        result['systems'][arm]={m:float(np.mean(v[m])) for m in ('pq','ssim','kl1000')}
        result['systems'][arm]['fad_clap']=float(PooledFAD(emb['clean'],v['emb'])(np.ones(len(ids))))
    assert result['candidate']==lock and set(result['systems'])==set(arms)
    save(out/'result.json',dict(**result,seconds=time.monotonic()-start))
if __name__=='__main__':
    with threadpool_limits(1):main(sys.argv[1])
