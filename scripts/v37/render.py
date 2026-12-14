"""Two private GPU packages, each renders two arms. No PCM24 export in this job."""
from scripts.v37.worker import *
import torch
from zipfile import ZipFile,ZIP_STORED
from scripts.extension.v5_c3_release import SMOKE_IDS

def main(part):
    started=time.monotonic()
    versions=install()
    rows,ref,a0,assets,checks=verify()
    assert torch.cuda.is_available()
    arms=[(M0,c3.LEARNED),(BASE,c3.FIXED)][part]
    models={a:load_model(checks[c3.LEARNED if a==M0 else a],a) for a in arms}
    paths={}
    records={}
    # Input order is identical to the registered C3b pass.
    with torch.inference_mode(), ZipFile(OUT/f'float{part}.zip','x',ZIP_STORED,allowZip64=True) as f:
        for i,row in enumerate(rows):
            sid=row['sample_id']
            x,s=read_pair(ref/(sid+'_input.flac'),a0/row['a0_path'],row['input_sha256'],row['a0_sha256'])
            xt,st=(torch.from_numpy(v)[None].cuda() for v in (x,s))
            paths[sid]={}
            records[sid]={}
            for name,model in models.items():
                y,diag=model.forward_track(xt,st)
                if name==BASE:
                    rs=torch.sqrt(st.square().mean()+1e-12)
                    ry=torch.sqrt(y.square().mean()+1e-12)
                    if rs>1e-6 and ry>1e-6:y=y*rs/ry
                wave=y[0].T.contiguous().cpu().numpy()
                if wave.shape!=(N,2) or wave.dtype!=np.float32 or not np.isfinite(wave).all():raise ValueError(sid)
                p=TMP/name/(sid+'.flac')
                write_audio(p,wave)
                paths[sid][name]=p
                raw=wave.astype('<f4',copy=False).tobytes()
                f.writestr(name+'/'+sid+'.f32',raw)
                records[sid][name]=dict(sha256=hashlib.sha256(raw).hexdigest(),u=diag.get('u_eff_mean'),
                    peak=float(np.max(abs(wave))),frames=N)
                if name==M0:assert 0<=records[sid][name]['u']<=1
            if i%40==0:print('Render',part,i+1,'of',len(rows),flush=True)
    out=OUT/f'pcm16_{part}'
    score(rows,ref,paths,arms,assets,out,False)
    report=parity(rows,arms,out)
    save(OUT/f'parity{part}.json',dict(arms=report,records=records,versions=versions,build=read(Path('build.json')),
         protocol=sha(Path('A1.json')),seconds=time.monotonic()-started,peak_vram=torch.cuda.max_memory_allocated()))
    print('C3b PCM16',report,flush=True)
if __name__=='__main__':main(int(sys.argv[1]))
