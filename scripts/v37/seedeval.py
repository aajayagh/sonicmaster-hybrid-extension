"""Apply exactly the one selected configuration to both registered replication seeds."""
from .worker import *
from .export import envelope
from .summary import groups,panel,guard_table,hard
from threadpoolctl import threadpool_limits
from zipfile import ZipFile
import torch
def main():
    versions=install()
    lock=read(Path('candidate.json'))
    assert lock['arm'] in (M0,c3.LEARNED) and lock['seed']==20261201
    rows,ref,a0,assets,checks=verify()
    seeds=['20261202','20261203']
    models={};history={}
    for seed in seeds:
        root=single('trained.json','sc203-v37-seed'+seed+'-r1')
        record=read(root)
        f=single('best.pt','sc203-v37-seed'+seed+'-r1')
        assert record['job']==int(seed) and sha(f)==record['checkpoint_sha256']
        assert record['split_sha256']==P['release']['split_sha256'] and 6<=record['epoch']<=20
        assert record['radar']['checkpoint_sha256']==sha(checks['standalone_u'])
        models[seed]=load_model(f,lock['arm'])
        history[seed]=record
    paths={}
    with torch.inference_mode():
        for r in rows:
            sid=r['sample_id']
            x,s=read_pair(ref/(sid+'_input.flac'),a0/r['a0_path'],r['input_sha256'],r['a0_sha256'])
            xt,st=(torch.from_numpy(v)[None].cuda() for v in (x,s))
            paths[sid]={}
            for k,v in models.items():
                y,_=v.forward_track(xt,st)
                out=TMP/k/(sid+'.flac')
                wave24(out,envelope(y[0].T.contiguous().cpu().numpy(),s.T,lock['kappa']))
                paths[sid][k]=out
    out=OUT/'seeds'
    score(rows,ref,paths,seeds,assets,out,True)
    ids=[r['sample_id'] for r in rows]
    values=panel(out,ids,seeds,True)
    prior=reference()
    values.update(panel(prior,ids,['input','A0'],True))
    with np.load(prior/'embeddings.npz',allow_pickle=False) as z:clean=z['clean']
    arm={.5:'k05',1:'k1'}.get(lock['kappa'],lock['arm'])
    folder='panel2' if lock['kappa'] else 'panel0'
    path=single(folder+'/receipt.json').parent
    values['20261201']=panel(path,ids,read(path/'receipt.json')['arms'])[arm]
    allseeds=['20261201',*seeds]
    results=groups(rows,values,clean,[(s,'A0') for s in allseeds]+[(s,'20261201') for s in seeds])
    stats={}
    for group,data in results.items():
        scores=data['systems']
        stats[group]={}
        for name in scores['20261201']:
            v=[scores[k][name] for k in allseeds]
            stats[group][name]=dict(mean=float(np.mean(v)),sd=float(np.std(v,ddof=1)))
    guards=guard_table(rows,values,allseeds)
    save(out/'result.json',dict(systems=allseeds,groups=results,by_group=stats,guards=guards,receipts=history,versions=versions,
         hard_gate={s:hard(s,results['all']['systems'],guards) for s in allseeds},deployment_seed=20261201,build=read(Path('build.json'))))
if __name__=='__main__':
    with threadpool_limits(1):main()
