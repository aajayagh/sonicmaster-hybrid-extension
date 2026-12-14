"""Generate independent corruptions once. No teacher, candidate or perceptual scores."""
from pathlib import Path
import json,hashlib,os,sys,subprocess,csv,math
from collections import Counter
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly,fftconvolve
from scripts.v37.external import sha

OUT=Path('/kaggle/working')
IN=Path('/kaggle/input')
ROOT=Path.cwd()
def read(path):return json.loads(path.read_bytes())
def save(name,value):
    p=OUT/name
    with p.open('x') as f:json.dump(value,f,indent=2,allow_nan=False)
def crop(file):
    y,sr=sf.read(file,frames=1323000,dtype='float32',always_2d=True)
    assert y.shape==(1323000,2) and sr==44100 and np.isfinite(y).all() and np.any(y)
    return y
def main():
    m,=IN.rglob('maestro/manifest.json')
    r,=IN.rglob('responses/receipt.json')
    lock=read(ROOT/'stage.json')
    assert sha(m.read_bytes())==lock['manifest'] and sha(r.read_bytes())==lock['ir']
    rows=read(m)['rows']
    assert len({x['source_id'] for x in rows})==110
    assert len({x['clip_sha256'] for x in rows})==110
    responses=read(r)['files']
    assert Counter(x['path'].split('/')[0] for x in responses)=={'mic':20,'real':12,'c5':17}
    for f in responses:assert sha((r.parent/f['path']).read_bytes())==f['sha256']
    selected=[x for x in rows if x['role']=='confirm']
    reserved=[x for x in rows if x['role']=='C5']
    assert (len(selected),len(reserved))==(60,50)
    val=read(ROOT/'val.json')['val_manifest.csv']['rows']
    train=read(ROOT/'split.json')
    original=set(train['train_sources']+train['val_sources'])
    assert len(original)==500 and not original.intersection(x['source_id'] for x in rows)
    refsha=set(read(ROOT/'refs.json')['files'].values())
    hashes=set()
    for row in rows:
        p=m.parent/(row['source_id']+'.flac')
        assert sha(p.read_bytes())==row['clip_sha256'] and row['clip_sha256'] not in refsha
        key=sha(crop(p).tobytes())
        assert key not in hashes
        hashes.add(key)
    subprocess.run([sys.executable,'-m','pip','install','--disable-pip-version-check','-q','pyroomacoustics==0.11.0'],check=True)
    work=ROOT/'creation'
    work.mkdir()
    inputs=OUT/'inputs'
    inputs.mkdir()
    (work/'targets').symlink_to(m.parent)
    (work/'degraded').symlink_to(inputs)
    (work/'mic').symlink_to(r.parent/'mic')
    (work/'real').symlink_to(r.parent/'real')
    original_files=ROOT/'upstream'
    for file,expected in lock['generator'].items():
        p=original_files/file
        assert sha(p.read_bytes())==expected
        source=p.read_text()
        for old,new in [('/dataset/targets','targets'),('/dataset/degrads2','degraded'),('/degradchunks/','./'),('/smallpoli/irs','mic'),('/rirs','real')]:
            source=source.replace(old,new)
        source=source.replace("glob(rir_folder+'/*')","sorted(glob(rir_folder+'/*'))")
        source=source.replace("glob(ir_folder+'/*')","sorted(glob(ir_folder+'/*'))")
        source=source.replace("print('ERROR'+str(e))","raise")
        if file=='deg_functions.py':
            # Same conversion as pyroomacoustics 0.9 ShoeBox, before absorption= was removed.
            old='pra.ShoeBox(room_size, absorption=absorption, max_order=max_order, fs=fs)'
            new='pra.ShoeBox(room_size, materials=pra.Material(energy_absorption=1.-(1.-absorption)**2), max_order=max_order, fs=fs)'
            assert source.count(old)==1
            source=source.replace(old,new)
        (work/file).write_text(source)
    with (work/'tarchunk_0.jsonl').open('x') as dest:
        for x in selected:print(json.dumps({'id':x['source_id'],'vocalinstrumental':'instrumental'}),file=dest)
    subprocess.run([sys.executable,'-u','degrade_final_chunks.py','0'],cwd=work,check=True,
                   env=dict(os.environ,PYTHONHASHSEED='42',OPENBLAS_NUM_THREADS='1'))
    generated=[json.loads(s) for s in (work/'degchunkb_0.jsonl').read_text().splitlines()]
    assert len(generated)==420 and {v['id'] for v in generated}=={f"{s['source_id']}_deg{i}" for s in selected for i in range(1,8)}
    def severity(x,c):
        return dict(delta_rms_db=float(10*np.log10((np.mean(x*x)+1e-12)/(np.mean(c*c)+1e-12))),
             relative_error_db=float(10*np.log10((np.mean((x-c)**2)+1e-12)/(np.mean(c*c)+1e-12))),
             near_clip=float(np.mean(np.abs(x)>=.9999)))
    records=[]
    for t in generated:
        sid=t['id'];src=t['source_id']
        p=inputs/(sid+'.flac')
        x=crop(p);c=crop(m.parent/(src+'.flac'))
        records.append(dict(sample_id=sid,source_id=src,degradations=sorted(t['degradations_specifics']),prompt=t['prompt'],
            parameters=t['degradation_tracking'],hidden_clipping=t['hidden_clipping'],input_sha256=sha(p.read_bytes()),**severity(x,c)))
    assert Counter(len(x['degradations']) for x in records)=={1:240,2:120,3:60}
    stats=dict(generated=Counter(tag for rr in records for tag in rr['degradations']),
        val=Counter(t for rr in val for t in rr['degradations_specifics'].split(';') if t),
        confirm_sources=60,confirm_clips=420,reference_sources=80,reference_clips=560,
        hidden_clipping=sum(int(bool(x['hidden_clipping'][0])) for x in records),
        p10_p50_p90={k:np.quantile([x[k] for x in records],[.1,.5,.9]).tolist() for k in ('delta_rms_db','relative_error_db','near_clip')},
        scope='MAESTRO instrumental. Val tag audit only until Val audio is verified. Detmold replaces unavailable selected OpenAIR files. Source namespace, exact PCM within cohort and Val FLAC hashes checked. No test access.')
    save('audit.json',stats)
    save('corruptions.json',dict(rows=records,build=lock))
    sys.path.insert(0,str(work))
    from deg_functions import reduce_brightness,clip_audio_choice
    other=OUT/'c5'
    other.mkdir()
    unseen=[]
    for i,t in enumerate(reserved):
        src=t['source_id']
        a=crop(m.parent/(src+'.flac')).T
        a=a-a.mean(1,keepdims=True)
        tag=['real','clip','bright'][i%3]
        if tag=='real':
            name=f'ir{12+i//3:02d}.wav'
            ir,sr=sf.read(r.parent/'c5'/name,dtype='float32',always_2d=True)
            ir=resample_poly(ir,44100,sr,axis=0)
            ir=ir[min(np.argmax(ir,axis=0)):]
            wave=np.array([fftconvolve(ch,h)[:a.shape[1]] for ch,h in zip(a,ir.T,strict=True)])
            wave*=min(1,.98/max(abs(wave).max(),1e-10))
            prompt='Remove the excess reverberation from the music.'
        elif tag=='clip':
            wave=clip_audio_choice(a,7)
            prompt='Reduce the clipping and reconstruct the lost audio, please.'
        else:
            wave=reduce_brightness(a,44100,gain_db=18)
            prompt='Restore the high frequencies to brighten this music.'
        p=other/(src+'.flac')
        sf.write(p,wave.T,44100,subtype='PCM_16')
        crop(p)
        unseen.append(dict(source_id=src,sample_id=src,degradations=[tag],prompt=prompt,input_sha256=sha(p.read_bytes())))
    save('c5.json',dict(rows=unseen))
if __name__=='__main__':main()
