"""D031 preparation / frozen teacher / matched evaluation, one GPU per subprocess."""
import sys,time,json,os,math,hashlib
from pathlib import Path
import numpy as np
import torch,soundfile as sf
from scipy import signal
from common import config,valid,mark,js,sha,checkpoint_read
from plan31 import SR,build,PAPER19
import augment31 as aug
import replay as r
from net31 import model,predict

def context(x):
    m=x.mean(0);s=(x[0]-x[1])*.5
    rms=lambda v:np.sqrt(np.mean(v*v,dtype=np.float64)+1e-9)
    env=np.sqrt(np.mean(x.reshape(2,-1,441)**2,axis=(0,2))+1e-9)
    return np.clip(np.array([np.log(rms(x)),np.log(np.max(abs(x))+1e-8)-np.log(rms(x)),np.log(rms(s)/rms(m)),np.std(np.log(env)),*np.quantile(np.log(env)-np.log(rms(x)),[.1,.5,.9]),np.mean(abs(np.diff(np.log(env))))],np.float32),-12,12)
def center8(x):return x[:,11*SR:19*SR].copy()
def measured(part):
    part='calibration' if part=='stress_calibration' else part
    ret=[]
    for v in r.rir_groups[part]:
        h,s=sf.read(v['path'],dtype='float32',always_2d=True);d=math.gcd(s,SR)
        h=signal.resample_poly(h,SR//d,s//d,axis=0)[:2*SR].T
        ret.append(np.repeat(h,2,axis=0) if h.shape[0]==1 else h)
    assert len(ret)>0
    return ret
def get(row,irs):
    if row['origin']=='historical':
        g,x,p,stamp=r.example(row);ops=[];kinds=[row['kind']]
    else:
        g=r.read30(row['track'],row['window'])
        x,ops,kinds=aug.make(g,row,irs)
        p={}
        if row['kind']=='clipping':p['threshold']=ops[0]['threshold']
        stamp=dict(input_sha256=r.waveform_hash(x),reference_sha256=r.waveform_hash(g))
    return g,x,p,stamp,ops,kinds

def save_npz(path,tok,**arrays):
    path.parent.mkdir(parents=True,exist_ok=True);tmp=path.with_suffix('.part')
    with tmp.open('wb') as f:
        np.savez(f,**arrays);f.flush();os.fsync(f.fileno())
    os.replace(tmp,path);mark(path,tok)
def fit_one(row,cfg,irs):
    g,x,p,stamp,ops,kinds=get(row,irs)
    a=r.anchor(x);c=context(x);meta,arr=aug.encode(ops)
    path=cfg['out']/'fit'/(row['cache_id']+'.npz')
    info=dict(cache_id=row['cache_id'],stamp=stamp,op=meta,kinds=kinds,threshold=float(p.get('threshold',np.inf)),clean=row['kind']=='clean')
    save_npz(path,cfg['token'],x=center8(x),a=center8(a),g=center8(g),c=c,meta=np.array(json.dumps(info)),**arr)
def guarded_target(outputs,anchor,g,kind,kinds):
    # 8s central target. Local waveform and spectral guard; task metric guard across same 8s.
    names=sorted(outputs);base=center8(anchor);gt=center8(g)
    vals={k:v[:,SR:9*SR].copy() for k,v in outputs.items()}
    targets=[k for k in kinds if k in PAPER19] if kind=='mixed3' else ['destereo' if kind=='mono' else kind]
    targets=[k for k in targets if k in PAPER19]
    if not targets and kind=='mixed3':targets=['clipping','destereo','volume']
    gf={k:r.paper_feature(gt,k) for k in targets};bf={k:r.paper_feature(base,k) for k in targets}
    def task(y):
        if not targets:return 0.
        return float(np.mean([r.paper_distance(r.paper_feature(y,k),gf[k],k)/(r.paper_distance(bf[k],gf[k],k)+1e-5) for k in targets]))
    eligible={k:task(v)<=1.02 for k,v in vals.items()}
    mask=np.zeros(8*SR,np.float32);tar=base.copy();counts={k:0 for k in names}
    def errors(u,v):
        scale=np.mean(v*v,dtype=np.float64)+1e-7
        nm=np.mean((u-v)**2,dtype=np.float64)/scale
        a=np.abs(np.fft.rfft(u,axis=-1));b=np.abs(np.fft.rfft(v,axis=-1))
        # spectral relative distance independent of section loudness.
        sp=np.sum((a-b)**2)/(np.sum(b*b)+1e-7)
        return nm,sp
    for i in range(8):
        sl=slice(i*SR,(i+1)*SR);reference=gt[:,sl];ref=base[:,sl];en,es=errors(ref,reference)
        vv=[];ww=[]
        for k,v in vals.items():
            if not eligible[k]:continue
            n,s=errors(v[:,sl],reference)
            if n<.98*en and s<=es*1.01+1e-7 and abs(v[:,sl]).max()<=max(1.,abs(ref).max())+1e-5:
                w=min(1.,max(0.,(en-n)/max(en,1e-6)));vv.append(v[:,sl]);ww.append(w);counts[k]+=1
        if ww and sum(ww)>0:
            tar[:,sl]=np.average(np.stack(vv),axis=0,weights=ww)
            mask[sl]=min(1.,sum(ww))
    return tar.astype(np.float32),mask,counts
def teacher_one(row,cfg,irs,T):
    path=cfg['out']/'fit'/(row['cache_id']+'.npz')
    assert valid(path,cfg['token'])
    with np.load(path,allow_pickle=False) as z:
        info=json.loads(z['meta'].item());savedx=z['x'];savedg=z['g'];saveda=z['a'];c=z['c']
    g,x,p,stamp,ops,kinds=get(row,irs)
    assert info['stamp']==stamp and np.array_equal(savedx,center8(x)) and np.array_equal(savedg,center8(g))
    a=r.anchor(x);assert np.allclose(saveda,center8(a),rtol=1e-5,atol=2e-6),'Anchor replay differs'
    out=T.render(row,x,a,c)
    tar,mask,counts=guarded_target(out,a,g,row['kind'],kinds)
    # Compact weights on 1-second segments; target float32 to avoid quantization artifacts.
    outpath=cfg['out']/'teacher'/(row['cache_id']+'.npz')
    save_npz(outpath,cfg['token'],target=tar,weights=mask[::SR],counts=np.array(json.dumps(counts)),
             meta=np.array(json.dumps(dict(cache_id=row['cache_id'],stamp=stamp,fit_sha=sha(path)))))
    print('[TEACHER MASK]',row['cache_id'],float(mask.mean()),counts,flush=True)
def fullmetric(row,y,g,x,p,stamp,name):
    m=r.metric(row,y,g,x,p,stamp,name)
    if row['partition']!='validation':
        m.update(r.calc(y,g));m.update(r.additional(y,g,x,row['kind'],p));m.update(r.extra(y,g))
    return m
def eval_one(row,cfg,irs,net,dev,ht,bas,demo):
    t=time.monotonic();g,x,p,stamp,ops,kinds=get(row,irs);c=context(x)
    anchor=None if cfg['variant']=='E' and row['partition']=='validation' else r.anchor(x)
    gc,xc=r.center(g),r.center(x);ac=xc if anchor is None else r.center(anchor)
    if cfg['variant']=='E':a=xc
    else:a=ac
    def ten(v):return torch.from_numpy(v[None]).to(dev)
    y=predict(net,ten(xc),ten(a),ten(c),cfg['variant'])[0].cpu().numpy()
    assert y.shape==gc.shape and np.isfinite(y).all()
    m=fullmetric(row,y,gc,xc,p,stamp,'D031_'+cfg['variant'])
    if row['origin']=='historical':
        b=bas.loc[row['cache_id']]
        assert all(b[k]==v for k,v in stamp.items()),'Historical baseline waveform mismatch'
        if np.isfinite(b.paper_input_error):assert np.isclose(m['paper_input_error'],b.paper_input_error,rtol=2e-4,atol=1e-9),('Metric parity',row['cache_id'])
    m.update(checkpoint_sha256=ht,runtime_with_metrics_s=time.monotonic()-t)
    extra=[]
    if row['partition'] in ('calibration','stress_calibration'):
        for name,w in [('D028_EQ_M2_CTX30',ac),('COPY',xc)]:
            b=fullmetric(row,w,gc,xc,p,stamp,name);extra.append(b)
    path=cfg['out']/'eval'/(row['cache_id']+'.json');etok=cfg['token']+':'+ht
    if row['cache_id'] in demo:
        w=cfg['out']/'listening'/(row['kind']+'_'+row['track']+'_'+row['cache_id']+'.wav');w.parent.mkdir(exist_ok=True)
        tmp=w.with_suffix('.part');sf.write(tmp,y.T,SR,format='WAV',subtype='FLOAT');os.replace(tmp,w);mark(w,etok)
    js(path,dict(candidate=m,comparators=extra));mark(path,etok)
def run():
    cfg=config();stage=sys.argv[2];rank=int(sys.argv[3]);out=cfg['out'];tok=cfg['token']
    assert torch.cuda.device_count()==1 and rank in (0,1);dev=torch.device('cuda:0');torch.cuda.set_device(0);torch.set_num_threads(2)
    torch.manual_seed(312026);torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
    fit,ev,teacher_ids=build(cfg['root'])
    r.init(cfg['root'],cfg['data'],cfg['bank'],cfg['rir'],dev)
    irs_fit=measured('fit');irs_cal=measured('calibration')
    if stage=='prep':
        print('[WORKER READY]',stage,rank,flush=True)
        for i,row in enumerate(fit[rank::2]):
            p=out/'fit'/(row['cache_id']+'.npz')
            if not valid(p,tok):fit_one(row,cfg,irs_fit)
            print('[FIT]',rank,i+1,'/',len(fit[rank::2]),row['cache_id'],flush=True)
    elif stage=='teacher':
        rows=[q for q in fit if q['cache_id'] in set(teacher_ids)][rank::2]
        missing=[q for q in rows if not valid(out/'teacher'/(q['cache_id']+'.npz'),tok)]
        if missing:
            import teacher31 as T
            T.init(cfg['root'],cfg['bank'],dev)
        print('[WORKER READY]',stage,rank,flush=True)
        for i,row in enumerate(rows):
            p=out/'teacher'/(row['cache_id']+'.npz')
            if not valid(p,tok):teacher_one(row,cfg,irs_fit,T)
            print('[TEACHER]',rank,i+1,'/',len(rows),row['cache_id'],flush=True)
    elif stage=='eval':
        p=out/'TRAIN.zip';st=checkpoint_read(p,tok);assert st['step']==cfg['steps']
        net=model(cfg['variant']).to(dev);net.load_state_dict(st['model'],strict=True);net.eval();ht=sha(p);etok=tok+':'+ht
        import pandas as pd
        bas=pd.read_csv(cfg['root']/'historical_metrics.csv',low_memory=False)
        bas=bas[bas.method=='COPY'].set_index('cache_id');assert len(bas)==612 and bas.index.is_unique
        demo={min(q['cache_id'] for q in ev if q['partition']=='validation' and q['kind']==k) for k in PAPER19+['clean','mixed3','mono']}
        print('[WORKER READY]',stage,rank,flush=True)
        for i,row in enumerate(ev[rank::2]):
            p=out/'eval'/(row['cache_id']+'.json')
            w=out/'listening'/(row['kind']+'_'+row['track']+'_'+row['cache_id']+'.wav')
            if not valid(p,etok) or (row['cache_id'] in demo and not valid(w,etok)):
                eval_one(row,cfg,irs_cal,net,dev,ht,bas,demo)
            print('[EVAL]',rank,i+1,'/',len(ev[rank::2]),row['cache_id'],flush=True)
    else:raise ValueError(stage)
if __name__=='__main__':run()
