"""Each locked replica uses one render and one CPU panel. Pool only after both arrive."""
from pathlib import Path
import sys
import time

import numpy as np
from threadpoolctl import threadpool_limits
import torch

from .worker import (M0,P,OUT,TMP,load_model,read,read_pair,save,sha,single,install,score,verify,reference)
from .export import envelope
from .summary import groups,panel,guard_table,hard
from .transfer import AudioExport,restore

REPS=['20261202','20261203']


def render(seed,lock,pins,rows,ref,a0,checks,versions):
    parent=f'sc203-v37-seed{seed}-r1'
    src=single('receipt.json',parent)
    assert sha(src)==pins['trained'][seed]
    record=read(src)
    f=single('best.pt',parent)
    assert record['job']==int(seed) and sha(f)==record['checkpoint_sha256']
    assert record['split_sha256']==P['release']['split_sha256'] and 6<=record['epoch']<=20
    assert record['manifest_sha256']==P['release']['crop_manifest_sha256']
    assert record['radar']['checkpoint_sha256']==sha(checks['standalone_u'])
    model=load_model(f,lock['arm'])
    start=time.monotonic()
    ids=[r['sample_id'] for r in rows]
    with torch.inference_mode(), AudioExport('seeds',[seed],ids) as output:
        for i,r in enumerate(rows):
            sid=r['sample_id']
            x,s=read_pair(ref/(sid+'_input.flac'),a0/r['a0_path'],r['input_sha256'],r['a0_sha256'])
            xt,st=(torch.from_numpy(v)[None].cuda() for v in (x,s))
            y,_=model.forward_track(xt,st)
            output.put(seed,sid,envelope(y[0].T.contiguous().cpu().numpy(),s.T,lock['kappa']))
            if (i+1)%40==0:
                print('Seed render',i+1,flush=True)
    output.finish(dict(receipts={seed:record},candidate=lock,versions=versions,seconds=time.monotonic()-start,
                       peak_vram=torch.cuda.max_memory_allocated(),execution=pins['execution']))


def restore_scores(src,pins):
    assert sha(src)==pins['replication_manifest']
    index=read(src)
    assert index['candidate']==pins['candidate'] and index['execution']==pins['execution']
    assert set(index['seeds'])==set(REPS)
    for seed,expected in zip(REPS,pins['scores'],strict=True):
        folder=TMP/('replicate_'+seed)
        folder.mkdir(parents=True,exist_ok=False)
        hashes=index['seeds'][seed]
        assert set(hashes)=={'receipt.json','pq.json','spectral.json','embeddings.npz'}
        assert hashes['receipt.json']==expected
        for name,h in hashes.items():
            source=src.parent/(seed+'_'+name.replace('.','_')+'.bin')
            assert sha(source)==h
            (folder/name).write_bytes(source.read_bytes())
        receipt=read(folder/'receipt.json')
        assert receipt['render']==pins['renders'][seed] and receipt['candidate']==pins['candidate']
        assert receipt['versions']==pins['versions'] and receipt['arms']==[seed]
        yield seed,folder


def main(part):
    assert part in (1,2,3,11,12)
    versions=install()
    lock=read(Path('candidate.json'))
    pins=read(Path('seed_lock.json'))
    assert pins['candidate']==sha(Path('candidate.json'))
    assert lock['arm']==M0 and lock['seed']==20261201 and lock['kappa']==0 and lock['gamma_override']==1
    rows,ref,a0,assets,checks=verify()
    if part in (11,12):
        return render(REPS[part-11],lock,pins,rows,ref,a0,checks,versions)
    assert pins['versions']==versions
    ids=[r['sample_id'] for r in rows]
    if part in (1,2):
        seed=REPS[part-1]
        manifest=single('seeds_manifest.json')
        assert sha(manifest)==pins['renders'][seed]
        meta=read(manifest)
        assert meta['ids']==ids and meta['arms']==[seed] and meta['candidate']==lock
        assert meta['execution']==pins['execution']
        begin=time.monotonic()
        paths=restore('seeds',meta,ids,[seed])
        out=OUT/('replicate_'+seed)
        score(rows,ref,paths,[seed],assets,out,True)
        panel(out,ids,[seed],True)
        save(out/'receipt.json',dict(arms=[seed],clips=560,sources=80,versions=versions,
            seconds=time.monotonic()-begin,render=sha(manifest),candidate=pins['candidate'],execution=pins['execution'],
            scores={p.name:sha(p) for p in out.iterdir() if p.is_file()}))
        return
    prior=reference()
    values=panel(prior,ids,['input','A0'],True)
    for seed,folder in restore_scores(single('replication_files.json'),pins):
        values.update(panel(folder,ids,[seed]))
    with np.load(prior/'embeddings.npz',allow_pickle=False) as z:
        clean=z['clean']
    receipt=single('panel0/receipt.json')
    assert sha(receipt)==pins['baseline'] and read(receipt)['versions']==versions
    values['20261201']=panel(receipt.parent,ids,read(receipt)['arms'])[lock['arm']]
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
         receipts=read(Path('training_history.json')),versions=versions,inputs=pins,hard_gate={s:hard(s,results['all']['systems'],guards)
         for s in allseeds},deployment_seed=20261201,build=read(Path('build.json'))))


if __name__=='__main__':
    with threadpool_limits(1):
        main(int(sys.argv[1]))
