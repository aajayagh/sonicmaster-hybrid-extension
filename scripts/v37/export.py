"""A1 and EnvA0 CPU workers. Refuse to export before the four PCM16 parity checks."""
from scripts.v37.worker import *
from scripts.extension.v4_models import BAND_WIDTHS,lr_to_ms,ms_to_lr,stft_ms,istft_ms
from zipfile import ZipFile
import torch

def gates():
    result={}
    for part in (0,1):
        parity=read(single(f'parity{part}.json'))
        assert parity['protocol']==sha(Path('A1.json')) and len(parity['records'])==P['clips']
        for arm,item in parity['arms'].items():
            assert item['passed'] and len(item['guard_delta'])==15
            assert max(map(abs,item['guard_delta'].values()))<=P['parity_first']['max_abs_guard']
            assert abs(item['mean_pq_delta'])<=P['parity_first']['max_abs_mean_pq']
            assert arm not in result
            result[arm]=item
    assert sorted(result)==sorted(P['arms'])
    return result

def float_wave(z,records,arm,sid):
    raw=z.read(arm+'/'+sid+'.f32')
    assert hashlib.sha256(raw).hexdigest()==records[sid][arm]['sha256']
    y=np.frombuffer(raw,dtype='<f4').reshape(N,2).copy()
    assert np.isfinite(y).all()
    return y

@torch.inference_mode()
def envelope(y,s,k):
    assert k in ENV['kappa']
    if k==0:return y.copy()
    a,b=(torch.from_numpy(v.T.copy())[None] for v in (y,s))
    ya,sa=(stft_ms(lr_to_ms(v)) for v in (a,b))
    def ltas(z):
        p=z.abs().square().mean(-1)
        return torch.stack([u.sum(-1) for u in p.split(BAND_WIDTHS,dim=-1)],dim=-1).clamp_min(1e-20)
    gain=((ltas(sa)/ltas(ya))**(k/2)).clamp(10**(-6/20),10**(6/20))[0].numpy()
    edges=np.r_[0,np.cumsum(BAND_WIDTHS)]
    centers=(edges[1:]+edges[:-1]-1)/2
    # The sample rate cancels on the log-frequency axis. DC takes the first gain.
    bins=np.maximum(np.arange(edges[-1]),centers[0])
    interp=np.stack([np.interp(np.log(bins),np.log(centers),g) for g in gain]).astype('float32')
    z=ya*torch.from_numpy(interp)[None,:,:,None]
    out=ms_to_lr(istft_ms(z,length=len(y)))
    return rms(out,b)[0].T.contiguous().numpy()

def env_cases(rows,ref,a0,z,records,smoke):
    paths={}
    trace=[]
    for i,r in enumerate(rows):
        start=time.monotonic()
        sid=r['sample_id']
        y=float_wave(z,records,M0,sid)
        _,s=read_pair(ref/(sid+'_input.flac'),a0/r['a0_path'],r['input_sha256'],r['a0_sha256'])
        paths[sid]={}
        for k,arm in [(0,'k0'),(.5,'k05'),(1,'k1')]:
            if not smoke and k==0:continue
            p=TMP/('smoke' if smoke else 'env')/arm/(sid+'.flac')
            v=envelope(y,s.T,k)
            wave24(p,v)
            identity=None
            if k==0:
                gold=TMP/'m0'/(sid+'.flac')
                wave24(gold,y)
                identity=float(abs(array(p)-array(gold)).max())
                assert identity<=1e-6
            meta=dict(sample_id=sid,k=k,frames=len(v),finite=True,peak_before=float(abs(v).max()),
                      peak_after=float(abs(array(p)).max()),identity=identity,seconds_elapsed=time.monotonic()-start)
            trace.append(meta)
            paths[sid][arm]=p
        if i%40==0:print('EnvA0',i+1,flush=True)
    return paths,trace

def main(part):
    start=time.monotonic()
    parity=gates()
    versions=install()
    rows,ref,a0,assets,checks=verify()
    index=part if part in (0,1) else 0
    records=read(single(f'parity{index}.json'))['records']
    assert sorted(records)==[r['sample_id'] for r in rows]
    where=OUT/f'panel{part}'
    where.mkdir()
    info=dict(parity=parity,versions=versions,build=read(Path('build.json')),protocol=sha(Path('A1.json')))
    with ZipFile(single(f'float{index}.zip')) as f:
        paths={}
        if part in (0,1):
            arms=[(M0,c3.LEARNED),(BASE,c3.FIXED)][part]
            for sid in records:
                paths[sid]={}
                for arm in arms:
                    p=TMP/arm/(sid+'.flac')
                    wave24(p,float_wave(f,records,arm,sid))
                    paths[sid][arm]=p
        elif part==2:
            cases={r['sample_id']:r for r in rows}
            subset=[cases[k] for k in ENV['smoke_ids']]
            assert len(set(r['source_id'] for r in subset))==8
            _,trace=env_cases(subset,ref,a0,f,records,True)
            save(where/'smoke.json',trace)
            assert len(trace)==24 and max(x['peak_after'] for x in trace)<=1
            paths,trace=env_cases(rows,ref,a0,f,records,False)
            save(where/'env_trace.json',trace)
            arms=['k05','k1']
        elif part==3:
            arms=['M2']
            switched=[]
            for row in rows:
                sid=row['sample_id']
                v=float_wave(f,records,M0,sid)
                if records[sid][M0]['u']>=.5:
                    p=a0/row['a0_path']
                    assert sha(p)==row['a0_sha256']
                    v=array(p,N)
                    switched.append(sid)
                p=TMP/'M2'/(sid+'.flac')
                wave24(p,v)
                paths[sid]={'M2':p}
            info['switched']=switched
        else:raise ValueError(part)
    score(rows,ref,paths,arms,assets,where,True)
    save(where/'receipt.json',dict(**info,arms=arms,seconds=time.monotonic()-start,
        scores={p.name:sha(p) for p in where.iterdir() if p.is_file()}))
if __name__=='__main__':main(int(sys.argv[1]))
