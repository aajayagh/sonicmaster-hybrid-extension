"""One 420-clip inference pass, disjoint CPU columns, one paired reduction."""
from pathlib import Path
import sys
import time

import numpy as np
from threadpoolctl import threadpool_limits
import torch

from .confirm import preflight, models, infer
from .roster import require
from .summary import groups, guard_table, hard, panel
from .transfer import AudioExport, restore
from .worker import (BASE, P, OUT, TMP, N, array, c3, install, listing, read,
                     save, score, sha, single)

COHORT='independent'
RENDERED=[BASE,'candidate']
ARMS=['input','A0',*RENDERED]


def render(lock,current,identity,versions):
    start=time.monotonic()
    model,base,_=models(lock)
    ids=[r['sample_id'] for r,*_ in current]
    diagnostics=[]
    with AudioExport(COHORT,RENDERED,ids) as export:
        for i,(row,x,_,s,_) in enumerate(current):
            sid=row['sample_id']
            y,b,d=infer(model,base,array(x,N),array(s,N),lock['kappa'])
            export.put(BASE,sid,b)
            export.put('candidate',sid,y)
            diagnostics.append(dict(id=sid,u_eff_mean=float(d['u_eff_mean']),sha256=export.hashes['candidate'][sid]))
            if (i+1)%20==0:
                print('Independent render',i+1,flush=True)
    export.finish(dict(cohort=COHORT,sources=60,clips=420,candidate=lock,ordered_ids=identity,
                       versions=versions,diagnostics=diagnostics,seconds=time.monotonic()-start,
                       peak_vram=torch.cuda.max_memory_allocated()))


def references(current):
    rows=[]
    root=TMP/'reference'
    root.mkdir(parents=True,exist_ok=True)
    for row,x,c,_,_ in current:
        sid,src=row['sample_id'],row['source_id']
        (root/(sid+'_input.flac')).symlink_to(x)
        dst=root/(src+'_clean.flac')
        if not dst.exists():
            dst.symlink_to(c)
        require(dst.resolve()==c.resolve(),'Clean grouping changed')
        rows.append(dict(sample_id=sid,source_id=src,frames=N,degradations=row['degradations']))
    return root,rows


def score_column(i,rows,root,current,manifest,render_hash,versions):
    start=time.monotonic()
    arm=ARMS[i]
    ids=manifest['ids']
    if arm in RENDERED:
        paths=restore(COHORT,manifest,ids,[arm])
    else:
        paths={r['sample_id']:{arm:x if i==0 else s} for r,x,_,s,_ in current}
    assets=single('v36_scorers.json').parent
    for name,h in P['scorers'].items():
        require(sha(assets/name)==h,'Scorer drift')
    out=OUT/f'ind_column_{i}'
    score(rows,root,paths,[arm],assets,out,False)
    emb=c3.embed(listing(rows,root,paths),assets,[arm],include_clean=i==0)
    require(all(v.shape==(420,512) and np.isfinite(v).all() for v in emb.values()),'Invalid embedding')
    np.savez_compressed(out/'embeddings.npz',ids=ids,**emb)
    panel(out,ids,[arm],True)
    save(out/'receipt.json',dict(arms=[arm],cohort=COHORT,clips=420,sources=60,
         render=render_hash,versions=versions,build=read(Path('build.json')),
         seconds=time.monotonic()-start,scores={p.name:sha(p) for p in out.iterdir() if p.is_file()}))


def reduce_columns(rows,manifest,render_hash,build,versions):
    start=time.monotonic()
    records=build['pinned_inputs']['scores']
    require(len(records)==len(ARMS),'Wrong number of score columns')
    values={}
    for i,(arm,expected) in enumerate(zip(ARMS,records,strict=True)):
        src=single(f'ind_column_{i}/receipt.json')
        meta=read(src)
        require(sha(src)==expected and meta['render']==render_hash,'Mismatched column')
        require(meta['versions']==versions and meta['arms']==[arm],'Mixed CPU versions or arms')
        values.update(panel(src.parent,manifest['ids'],[arm]))
        if i==0:
            with np.load(src.parent/'embeddings.npz',allow_pickle=False) as data:
                clean=data['clean']
    contrasts=[('candidate','A0'),('candidate',BASE),(BASE,'A0')]
    res=groups(rows,values,clean,contrasts)
    guards=guard_table(rows,values,['candidate',BASE])
    metrics=res['all']['paired_contrasts']['candidate_minus_A0']
    ok=hard('candidate',res['all']['systems'],guards)
    lower=metrics['ssim']['ci95'][0]
    result=dict(cohort=COHORT,candidate=manifest['candidate'],ordered_ids=manifest['ordered_ids'],
                sources=60,clips=420,diagnostics=manifest['diagnostics'],render=render_hash,
                groups=res,guards=guards,hard=ok,delta_pq=metrics['pq']['estimate'],ssim_lower=lower,
                passed=bool(ok and metrics['pq']['estimate']>=-.05 and lower>0),versions=versions,
                build=build,seconds=time.monotonic()-start)
    save(OUT/'independent/result.json',result)


def main(phase):
    versions=install()
    lock,build,current,identity=preflight(COHORT)
    require(len(current)==420 and build['phase']==phase,'Wrong execution stage')
    if phase=='render':
        return render(lock,current,identity,versions)
    receipt=single('independent_manifest.json')
    manifest=read(receipt)
    render_hash=sha(receipt)
    require(render_hash==build['pinned_inputs']['render'],'Different render')
    require(manifest['candidate']==lock and manifest['ordered_ids']==identity,'Candidate or ID drift')
    require(manifest['ids']==[r['sample_id'] for r,*_ in current],'Unexpected ordering')
    require(manifest['build']['files']==build['files'],'Code changed after rendering')
    require(versions==build['pinned_inputs']['cpu_versions'],'Scorer version drift')
    root,rows=references(current)
    if phase=='reduce':
        return reduce_columns(rows,manifest,render_hash,build,versions)
    require(phase in [f'column{i}' for i in range(4)],'Unknown column')
    score_column(int(phase[-1]),rows,root,current,manifest,render_hash,versions)


if __name__=='__main__':
    with threadpool_limits(1):
        main(sys.argv[1])
