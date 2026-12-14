"""Render both locked replicates once. Score each full Val arm, then pool by source."""
from pathlib import Path
import sys
import time

import numpy as np
from threadpoolctl import threadpool_limits
import torch

from .worker import (M0,P,OUT,load_model,c3,read,read_pair,save,sha,single,install,score,verify,reference)
from .export import envelope
from .summary import groups,panel,guard_table,hard
from .transfer import AudioExport,restore

REPS=['20261202','20261203']


def render(lock,pins,rows,ref,a0,checks,versions):
    models={}
    history={}
    bundle=single('replication_files.json')
    assert sha(bundle)==pins['replication_manifest']
    binding=read(bundle)
    assert binding['candidate']==pins['candidate'] and set(binding['seeds'])==set(REPS)
    for seed in REPS:
        src=bundle.parent/f'rep_{seed}.json'
        assert sha(src)==pins['trained'][seed]==binding['seeds'][seed]['receipt']
        record=read(src)
        f=bundle.parent/f'rep_{seed}.bin'
        assert binding['seeds'][seed]['checkpoint']==record['checkpoint_sha256']
        assert record['job']==int(seed) and sha(f)==record['checkpoint_sha256']
        assert record['split_sha256']==P['release']['split_sha256'] and 6<=record['epoch']<=20
        assert record['radar']['checkpoint_sha256']==sha(checks['standalone_u'])
        models[seed]=load_model(f,lock['arm'])
        history[seed]=record
    start=time.monotonic()
    ids=[r['sample_id'] for r in rows]
    with torch.inference_mode(), AudioExport('seeds',REPS,ids) as output:
        for i,r in enumerate(rows):
            sid=r['sample_id']
            x,s=read_pair(ref/(sid+'_input.flac'),a0/r['a0_path'],r['input_sha256'],r['a0_sha256'])
            xt,st=(torch.from_numpy(v)[None].cuda() for v in (x,s))
            for k,v in models.items():
                y,_=v.forward_track(xt,st)
                output.put(k,sid,envelope(y[0].T.contiguous().cpu().numpy(),s.T,lock['kappa']))
            if (i+1)%40==0:
                print('Seed render',i+1,flush=True)
    output.finish(dict(receipts=history,candidate=lock,versions=versions,seconds=time.monotonic()-start,
                       peak_vram=torch.cuda.max_memory_allocated()))


def main(part):
    versions=install()
    lock=read(Path('candidate.json'))
    pins=read(Path('seed_lock.json'))
    assert pins['candidate']==sha(Path('candidate.json'))
    assert lock['arm'] in (M0,c3.LEARNED) and lock['seed']==20261201
    rows,ref,a0,assets,checks=verify()
    if part==0:
        return render(lock,pins,rows,ref,a0,checks,versions)
    assert pins['versions']==versions
    ids=[r['sample_id'] for r in rows]
    manifest=single('seeds_manifest.json')
    assert sha(manifest)==pins['render']
    meta=read(manifest)
    assert meta['ids']==ids and meta['arms']==REPS and meta['candidate']==lock
    if part in (1,2):
        seed=REPS[part-1]
        begin=time.monotonic()
        paths=restore('seeds',meta,ids,[seed])
        out=OUT/('replicate_'+seed)
        score(rows,ref,paths,[seed],assets,out,True)
        panel(out,ids,[seed],True)
        save(out/'receipt.json',dict(arms=[seed],clips=560,sources=80,versions=versions,
            seconds=time.monotonic()-begin,render=sha(manifest),candidate=pins['candidate'],
            scores={p.name:sha(p) for p in out.iterdir() if p.is_file()}))
        return
    assert part==3
    prior=reference()
    values=panel(prior,ids,['input','A0'],True)
    for seed,expected in zip(REPS,pins['scores'],strict=True):
        p=single('replicate_'+seed+'/receipt.json')
        assert sha(p)==expected and read(p)['render']==pins['render'] and read(p)['versions']==versions
        values.update(panel(p.parent,ids,[seed]))
    with np.load(prior/'embeddings.npz',allow_pickle=False) as z:
        clean=z['clean']
    arm={.5:'k05',1:'k1'}.get(lock['kappa'],lock['arm'])
    folder='panel2' if lock['kappa'] else 'panel0'
    receipt=single(folder+'/receipt.json')
    assert sha(receipt)==pins['baseline'] and read(receipt)['versions']==versions
    values['20261201']=panel(receipt.parent,ids,read(receipt)['arms'])[arm]
    allseeds=['20261201',*REPS]
    results=groups(rows,values,clean,[(s,'A0') for s in allseeds]+[(s,'20261201') for s in REPS])
    stats={}
    for group,data in results.items():
        scores=data['systems']
        stats[group]={}
        for name in scores['20261201']:
            v=[scores[k][name] for k in allseeds]
            stats[group][name]=dict(mean=float(np.mean(v)),sd=float(np.std(v,ddof=1)))
    guards=guard_table(rows,values,allseeds)
    save(OUT/'seeds/result.json',dict(systems=allseeds,groups=results,by_group=stats,guards=guards,
         receipts=meta['receipts'],versions=versions,inputs=pins,hard_gate={s:hard(s,results['all']['systems'],guards)
         for s in allseeds},deployment_seed=20261201,build=read(Path('build.json'))))


if __name__=='__main__':
    with threadpool_limits(1):
        main(int(sys.argv[1]))
