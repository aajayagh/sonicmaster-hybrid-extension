"""Two-GPU synchronized training, global PCGrad, exact indexed schedule and local resume."""
import os,sys,time,json,datetime,hashlib
import numpy as np,torch,torch.distributed as dist
from common import config,valid,checkpoint_read,checkpoint_write,js,sha
from plan32 import SR,build,schedule,SEED,LR,WARM_SHA
from net31 import model,oldloss,targeted
from objective32 import groups,augmented,project,feature
import augment31
WARM_TOKEN='1d87c4275c0ea8ad16189b94e08aeaf2c6805bf89284524c5aaed5997deef0d7'
def ah(v):return hashlib.sha256(np.ascontiguousarray(v).tobytes()).hexdigest()
def item(index,center,fit,cfg,ids,dev):
    row=fit[index];cid=row['cache_id'];start=center-3*SR;end=start+6*SR
    assert start in (0,SR,2*SR)
    path=cfg['out']/'fit'/(cid+'.npz')
    with np.load(path,allow_pickle=False) as z:
        info=json.loads(z['meta'].item());x,g,a=[z[k][:,start:end].copy() for k in ('x','g','a')];c=z['c'].copy();ops=augment31.decode(z,info['op'])
    mask=np.abs(g)>info['threshold'];sm=target=weight=None
    def t(v):return torch.from_numpy(np.asarray(v))[None].to(dev)
    if cfg['variant'] in 'BDE' and cid in ids:
        with np.load(os.path.join(cfg['teacher_dir'],cid+'.npz'),allow_pickle=False) as z:
            sm=t(z['sm'][:,start:end].copy())
            if cfg['variant']=='E':
                target=[t(z[f'f{j}'][start//SR]) for j in range(4)];weight=[t(z[f'w{j}'][start//SR]) for j in range(4)]
    return t(x),t(a),t(g),t(c),t(np.float32(info['clean'])),[ops],t(mask),sm,target,weight
def synth(dev,num):
    gen=torch.Generator(device=dev).manual_seed(SEED+num)
    g=torch.randn((1,2,6*SR),device=dev,generator=gen)*.1;x=g.clamp(-.08,.08);a=x.clone();c=torch.zeros(1,8,device=dev)
    with torch.no_grad():f=feature(g,g.square().mean((1,2),keepdim=True).sqrt().clamp_min(1e-4));w=[torch.ones_like(v) for v in f]
    return x,a,g,c,torch.zeros(1,device=dev),[[dict(kind='clip',threshold=.08)]],g.abs()>.08,x*.9,f,w
def calc(net,b,arm,step):
    x,a,g,c,clean,ops,mask,sm,t,w=b;y=net(x,a,c);gg=groups(y,g,x,clean,ops,mask)
    if step<0:
        orig=oldloss(y,g,x,clean,'B')+targeted(y,g,x,clean,ops,mask)
        assert torch.allclose(sum(gg),orig,rtol=1e-5,atol=1e-6),'D031 objective changed'
    return augmented(gg,y,g,x,sm,clean,t,w,max(0,step),arm)
def flat(grads,params):
    return torch.cat([(g.detach() if g is not None else torch.zeros_like(p)).reshape(-1) for g,p in zip(grads,params)])
def sync(g):
    dist.all_reduce(g);g/=dist.get_world_size();assert torch.isfinite(g).all(),'Nonfinite globally reduced grad';return g
def train_step(net,opt,batches,arm,step,probe):
    params=list(net.parameters());n=sum(p.numel() for p in params);pc=arm in 'CDE'
    separate=pc or probe
    shared=torch.cat([torch.full((p.numel(),),name.split(".")[0] in ("stem","ctx","body","time"),device=p.device,dtype=torch.bool) for name,p in net.named_parameters()])
    accum=torch.zeros(4 if separate else 1,n,device=params[0].device)
    vals=torch.zeros(4,device=params[0].device)
    opt.zero_grad(set_to_none=True)
    for b in batches:
        ls=calc(net,b,arm,step)
        assert all(q.requires_grad and torch.isfinite(q).item() for q in ls),'Loss or autograd invalid'
        vals+=torch.stack([q.detach() for q in ls])/2
        if separate:
            for j,l in enumerate(ls):
                grad=torch.autograd.grad(l/2,params,allow_unused=True,retain_graph=j<3)
                accum[j]+=flat(grad,params)
        else:
            (sum(ls)/2).backward()
        del ls,b
    if not separate:accum[0]=flat([p.grad for p in params],params)
    sync(accum);sync(vals)
    diag=None
    if separate:
        backbone=accum[:,shared];norms=backbone.norm(dim=1);cos=(backbone@backbone.T)/(norms[:,None]*norms[None,:]).clamp_min(1e-20)
        if probe:diag=dict(step=step+1,norms=norms.cpu().tolist(),cosine=cos.cpu().tolist(),negative_pairs=int((cos.triu(1)<0).sum()),group_losses=vals.cpu().tolist())
        if pc:
            rng=np.random.default_rng(SEED+max(step,0));order=[rng.permutation(4).tolist() for _ in range(4)]
            grad=accum.sum(0);grad[shared]=project(backbone,order)
        else:grad=accum.sum(0)
    else:grad=accum[0]
    assert torch.isfinite(grad).all()
    pos=0
    for p in params:
        p.grad=grad[pos:pos+p.numel()].reshape_as(p).clone();pos+=p.numel()
    gn=torch.nn.utils.clip_grad_norm_(params,1.)
    assert torch.isfinite(gn);opt.step()
    return vals.cpu().tolist(),diag
def run():
    cfg=config();rank=int(os.environ['LOCAL_RANK']);dev=torch.device('cuda',rank);torch.cuda.set_device(dev)
    dist.init_process_group('nccl',timeout=datetime.timedelta(minutes=30))
    try:
        assert dist.get_world_size()==2
        torch.set_num_threads(2);torch.set_grad_enabled(True);torch.manual_seed(SEED);torch.cuda.manual_seed_all(SEED)
        torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False;torch.backends.cudnn.benchmark=False
        arm=cfg['variant'];net=model('C').to(dev)
        warm=cfg['root']/'weights/D031_C_TRAIN.bin';assert sha(warm)==WARM_SHA
        st=checkpoint_read(warm,WARM_TOKEN);assert st['step']==6000;net.load_state_dict(st['model'],strict=True);del st
        opt=torch.optim.AdamW(net.parameters(),lr=LR,weight_decay=1e-4)
        if len(sys.argv)>2 and sys.argv[2]=='pilot':
            # Check the differentiable implementation against the Numpy augmentation
            # independently of the actual training batch. Synthetic IR is a QA fixture only.
            from plan31 import PAPER19
            source=np.random.default_rng(SEED).normal(0,.07,(2,4*SR)).astype(np.float32)
            fixture=np.zeros((2,16001),np.float32);fixture[:,0]=1.;fixture[:,16000]=.2
            for i,k in enumerate(PAPER19+['mixed3','clean']):
                row=dict(kind=k,severity=2,seed=SEED+i)
                target,ops,_=augment31.make(source,row,[fixture])
                x=torch.from_numpy(source).to(dev).requires_grad_(True)
                y=augment31.apply_torch(x,ops)
                left,right=augment31.margins(ops);end=y.shape[-1]-right
                expected=torch.from_numpy(target[:,left:end]).to(dev)
                diff=(y[:,left:end]-expected).square().mean().sqrt()/expected.square().mean().sqrt().clamp_min(1e-4)
                assert diff.item()<.005,('Operator parity',k,float(diff))
                y[:,left:end].square().mean().backward()
                assert x.grad is not None and torch.isfinite(x.grad).all(),('Operator gradient',k)
            print('[OPERATOR CANARY PASS]',rank,21,flush=True)
            v=torch.tensor([[1.,0.],[1.,2.]],device=dev);order=[[1,0],[0,1]]
            assert torch.allclose(project(v,order),v.sum(0))
            v=torch.tensor([[1.,0.],[-1.,1.]],device=dev)
            assert torch.allclose(project(v,order),torch.tensor([.5,1.5],device=dev))
            v=torch.tensor([float(rank+1)],device=dev);assert sync(v).item()==1.5
            t=time.monotonic()
            for step in range(2):train_step(net,opt,(synth(dev,rank*4+j+step*8) for j in range(2)),arm,-1,True)
            # Check identical synchronized parameters after real update.
            p=flat(list(net.parameters()),list(net.parameters()));ref=p.clone();dist.broadcast(ref,src=0)
            assert torch.equal(p,ref),'Ranks diverged'
            torch.cuda.synchronize();print('[DUAL GPU CANARY PASS]',rank,'sec/step',(time.monotonic()-t)/2,'peak_GiB',torch.cuda.max_memory_allocated()/2**30,flush=True);return
        fit,_,ids=build(cfg['root']);ids=set(ids);out=cfg['out'];tok=cfg['token'];steps=cfg['steps'];coverage=0
        for r in fit[rank::2]:
            cid=r['cache_id'];p=out/'fit'/(cid+'.npz');assert valid(p,tok),p
            if arm in 'BDE' and cid in ids:
                with np.load(p,allow_pickle=False) as q, np.load(os.path.join(cfg['teacher_dir'],cid+'.npz'),allow_pickle=False) as z:
                    tm=json.loads(z['meta'].item());fm=json.loads(q['meta'].item())
                    assert tm['cache_id']==cid and tm['stamp']==fm['stamp'] and all(tm[k+'sha']==ah(q[k]) for k in ('x','g','a')),('Teacher/fit mismatch',cid)
        dist.barrier()
        if rank==0:
            sched=list(schedule(fit,ids,steps));cohort=sum(fit[i]['cache_id'] in ids for step in sched for i,c in step)
            js(out/'schedule_audit.json',dict(steps=steps,global_samples=4*steps,cohort_samples=cohort,cohort_fraction=cohort/(4*steps),schedule_sha=hashlib.sha256(json.dumps(sched).encode()).hexdigest()))
        path=out/'TRAIN.bin';start=0
        if path.exists():
            st=checkpoint_read(path,tok,dev);start=int(st['step']);assert 0<=start<=steps and st['steps']==steps
            net.load_state_dict(st['model'],strict=True);opt.load_state_dict(st['optim']);del st
        diagfile=out/'gradient_diagnostics.jsonl'
        if rank==0 and diagfile.exists():
            # Drop uncheckpointed diagnostic records when restarting an interrupted step range.
            rows=[json.loads(l) for l in diagfile.read_text().splitlines() if l.strip()]
            from common import atomic
            atomic(diagfile, ("".join(json.dumps(d)+"\n" for d in rows if d["step"]<=start)).encode())
        print('[TRAIN START/RESUME]',rank,start,flush=True)
        begin=time.monotonic()
        for si,items in enumerate(schedule(fit,ids,steps)):
            if si<start:continue
            probe=(si%100==0 or si==steps-1)
            batches=(item(i,c,fit,cfg,ids,dev) for i,c in items[rank*2:rank*2+2])
            vals,diag=train_step(net,opt,batches,arm,si,probe);step=si+1
            if rank==0:
                if diag:
                    with diagfile.open('a') as f:f.write(json.dumps(diag)+'\n')
                if step%10==0 or step==start+1:
                    dt=(time.monotonic()-begin)/(step-start)
                    print('[TRAIN]',step,'/',steps,'loss',round(sum(vals),5),'ETA_h',round(dt*(steps-step)/3600,2),'peak_GiB',round(torch.cuda.max_memory_allocated()/2**30,2),flush=True)
                if step%100==0 or step==steps:
                    checkpoint_write(path,dict(model=net.state_dict(),optim=opt.state_dict(),step=step,steps=steps),tok)
                    js(out/'train_status.json',dict(step=step,total_steps=steps,checkpoint_sha=sha(path)))
                    print('[TRAIN CHECKPOINT]',step,flush=True)
            if step%100==0 or step==steps:dist.barrier()
        assert checkpoint_read(path,tok)['step']==steps
    finally:dist.destroy_process_group()
if __name__=='__main__':run()
