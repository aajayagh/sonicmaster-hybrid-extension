"""Generate or replay MUSDB-HQ-1700. No model inference or metric evaluation."""
import argparse, concurrent.futures, hashlib, io, json, os, random, shutil
import subprocess, sys, textwrap, time
from pathlib import Path
for name in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[name] = '1'
import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
REV = 'ab32b2d456e461b6bbc188d666caf2eabefa2f31'
FILES = {
    'compressor': '8e936ed6ffa9ac34bd4d39a059160368465e5c85ca835e43f1eea9a3f78512d5',
    'deg_functions': 'a1c072f99b6f7fbf08fd480431000d5b152974332a19611cfca1f06b7f9be774',
    'degrade_final_chunks': 'c3a067e3004e717875e04ba813b60aaa735b0c12c523118ce89043e6ee367e5b',
    'prompt_functions': 'e8ce8b0a55277dcc83ebb2ec97b9caaf0b413f6ce3efb6466366eced6147b276',
}
GROUPS = dict(Dynamics=['comp','punch'], EQ='xband mic bright dark airy boom clarity mud warm vocal'.split(),
              Reverb=['small','big','mix','real'], Stereo=['stereo'], Amplitude=['clip','volume'])
GROUP = {k:g for g,t in GROUPS.items() for k in t}
def sha(x):
    return hashlib.sha256(x).hexdigest()

def seed(key):
    return int(sha(('HQ1700-v1/'+key).encode())[:8],16)

def cases(i):
    sid=f'HQ{i:02d}'
    rng=random.Random(seed(sid))
    eq=GROUPS['EQ'].copy()
    rng.shuffle(eq)
    # All ten EQs once in doubles; distribute the nine non-EQ effects.
    other=[k for k in GROUP if GROUP[k]!='EQ']
    pairs=other+[other[(i-1)%9]]
    rng.shuffle(pairs)
    triples=[]
    # Five triples with three different families; rotate repeated non-EQ effect.
    extra=other[(i+3)%9]
    pool=other+[extra]
    while True:
        rng.shuffle(pool)
        if all(GROUP[x]!=GROUP[y] for x,y in zip(pool[::2],pool[1::2])):break
    eq2=GROUPS['EQ'].copy()
    random.Random(seed('rotation')).shuffle(eq2)
    for j in range(5):
        triples.append([eq2[(i-1+2*j)%10],pool[2*j],pool[2*j+1]])
    tags=[[k] for k in GROUP]+[[a,b] for a,b in zip(eq,pairs)]+triples
    for j,row in enumerate(tags,1):
        key=f'{sid}_{j:02d}'
        ordered=sorted(row,key=lambda k:list(GROUPS).index(GROUP[k]))
        yield dict(sample_id=key,source_id=sid,group=['single','double','triple'][len(row)-1],
                   effects=ordered,seed=seed(key))

def upstream(cache):
    code={}
    for name,want in FILES.items():
        p=cache/(name+'.py')
        if not p.exists():
            url=f'https://raw.githubusercontent.com/AMAAI-Lab/SonicMaster/{REV}/dataset_scripts/{name}.py'
            p.write_bytes(subprocess.check_output(['curl','-fsSL','--retry','3',url]))
        raw=p.read_bytes()
        if sha(raw)!=want: raise ValueError(f'Upstream mismatch {name}')
        code[name]=raw.decode().replace('\r\n','\n')
    return code

def initialize(cache):
    global effect
    sources=upstream(cache)
    env={'__name__':'sonicmaster_dsp'}
    for name in ('compressor','prompt_functions','deg_functions'):
        code=sources[name].replace('import matplotlib.pyplot as plt','').replace('from compressor import FeedForwardCompressor','')
        code=code.replace("glob(ir_folder+'/*')","sorted(glob(ir_folder+'/*'))")
        code=code.replace('absorption=absorption, max_order=', 'materials=pra.Material(energy_absorption=1.-(1.-absorption)**2), max_order=')
        exec(compile(code,name+'.py','exec'),env)
    # Keep upstream DSP, strengths, tracking and prompts. Replace its 4/2/1 sampler.
    src=sources['degrade_final_chunks']
    body=textwrap.dedent(src[src.index('                    if "Dynamics" in degrad_groups:'):src.index('                    audio_out_name=')])
    fn="""def render(audio, tags, seed, mic_ir_folder, rirs):
    random.seed(seed)
    np.random.seed(seed)
    fs=44100
    N_rirs=len(rirs)
    degrad_groups=[GROUP[k] for k in tags]
    degrad_specific=tags
    degrad_tracking={k:[] for k in GROUPS}
    final_prompt=[]
    final_alt_prompt=[]
    reduce_prompt_reverb=False
    hidden_clipping=False
    audio=audio-np.mean(audio,axis=1,keepdims=True)
"""
    env.update(GROUP=GROUP,GROUPS=GROUPS)
    fn+=textwrap.indent(body,'    ')+'\n    random.shuffle(final_prompt)\n    random.shuffle(final_alt_prompt)\n    return audio, degrad_tracking, " ".join(final_prompt), " ".join(final_alt_prompt)\n'
    exec(compile(fn,'upstream_effects','exec'),env)
    effect=env['render']

def verify_ir(cache):
    refs=json.loads((cache/'ir.json').read_text('utf8'))
    if len(refs)!=32:raise ValueError('IR count')
    for row in refs:
        if sha((cache/row['file']).read_bytes())!=row['sha256']:raise ValueError(row['file'])
    for k,n in [('mic',20),('real',12)]:
        if len(list((cache/k).glob('*')))!=n:raise ValueError(k)
    frozen=HERE/'ir.json'
    if frozen.exists() and json.loads(frozen.read_text('utf8'))!=refs:raise ValueError('IR identity')

def run(job):
    i,cache,out,wait=job
    sid=f'HQ{i:02d}'
    path=cache/'clean'/(sid+'.flac')
    for _ in range(wait):
        if path.is_file():break
        time.sleep(1)
    x,sr=sf.read(path,dtype='int16',always_2d=True)
    assert sr==44100 and x.shape==(1323000,2) and np.any(x)
    clean_hash=sha(x.astype('<i2').tobytes())
    frozen=HERE/'sources.json'
    if frozen.exists() and json.loads(frozen.read_text('utf8'))[i-1]['pcm_sha256']!=clean_hash:
        raise ValueError(sid)
    target=out/sid
    target.mkdir(parents=True,exist_ok=True)
    mark=target/'records.json'
    if mark.exists():raise FileExistsError(mark)
    shutil.copyfile(path,target/'clean.flac')
    records=[]
    real=sorted(map(str,(cache/'real').glob('*.wav')))
    for row in cases(i):
        key=row['sample_id']
        y,params,p,alt=effect(x.T.astype('float32')/32768,row['effects'],row['seed'],str(cache/'mic'),real)
        y=y[:,:len(x)].T
        assert y.shape==x.shape and np.isfinite(y).all() and np.any(y)
        if shutil.disk_usage(target).free<1200000000:raise OSError('Disk reserve')
        dest=target/(key+'.flac')
        sf.write(dest,y,44100,subtype='PCM_16')
        pcm,sr=sf.read(dest,dtype='int16',always_2d=True)
        assert sr==44100 and pcm.shape==x.shape and np.any(pcm) and not np.array_equal(x,pcm)
        assert sorted(v[0] for v in params.values() if v)==sorted(row['effects'])
        row.update(prompt=p,alt_prompt=alt,parameters=params,clean_sha256=clean_hash,
                   input_sha256=sha(pcm.astype('<i2').tobytes()),peak_overflows=int((np.abs(y)>1).sum()))
        records.append(row)
    if (HERE/'manifest.jsonl').exists():
        expected=[json.loads(l) for l in (HERE/'manifest.jsonl').read_text('utf8').splitlines() if sid in l[:48]]
        if any(a['input_sha256']!=b['input_sha256'] for a,b in zip(records,expected,strict=True)):
            raise ValueError('PCM mismatch '+sid)
    mark.write_text(json.dumps(records,indent=2,allow_nan=False,default=lambda v:v.item()),'utf8')
    print(sid,len(records),'OK',flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('cache',type=Path)
    ap.add_argument('output',type=Path)
    ap.add_argument('--first',type=int,default=1)
    ap.add_argument('--last',type=int,default=50)
    ap.add_argument('--jobs',type=int,default=2)
    ap.add_argument('--wait',type=int,default=0)
    args=ap.parse_args()
    assert 1<=args.first<=args.last<=50
    upstream(args.cache)
    verify_ir(args.cache)
    jobs=[(i,args.cache,args.output,args.wait) for i in range(args.first,args.last+1)]
    with concurrent.futures.ProcessPoolExecutor(args.jobs,initializer=initialize,initargs=(args.cache,)) as ex:
        list(ex.map(run,jobs))
