"""Validate protocol and optional local PCM. No model loading, listening or scoring."""
from pathlib import Path
import argparse, csv, hashlib, json, collections, sys
from build import cases, GROUP, FILES, REV, HERE, sha
import numpy as np
import soundfile as sf

def check(condition, message):
    if not condition:
        raise ValueError(message)

def folder(roots, sid):
    paths=[root/sid for root in roots if (root/sid/'records.json').exists()]
    check(len(paths)==1, f'Expected one complete folder for {sid}')
    return paths[0]

def pcm(path, digest):
    with sf.SoundFile(path) as f:
        check((f.samplerate,f.channels,f.frames,f.subtype)==(44100,2,1323000,'PCM_16'),str(path))
        y=f.read(dtype='int16')
    check(sha(y.astype('<i2',copy=False).tobytes())==digest,str(path))
    check(np.any(y),f'Silent {path}')
    return y

def validate(rows, sources, roots=(), index=None):
    by_id={s['source_id']:s for s in sources}
    check(len(by_id)==len(sources)==len({s['path'] for s in sources})==50,'50 source files')
    check(len({s['pcm_sha256'] for s in sources})==50,'duplicate reference')
    check(all(s['path'].startswith('test/') and s['path'].endswith('/mixture.wav') and s['start']==15 and s['seconds']==30 for s in sources),'split/crop')
    check(len(rows)==len({r['sample_id'] for r in rows})==1700,'1700 unique IDs')
    check(len({r['seed'] for r in rows})==1700,'seed conflict')
    counts=collections.Counter()
    coverage={g:collections.Counter() for g in ('single','double','triple')}
    quiet_stereo=[]
    paths=[]
    for i in range(1,51):
        sid=f'HQ{i:02d}'
        group=[row for row in rows if row['source_id']==sid]
        check(len(group)==len({tuple(row['effects']) for row in group})==34,sid)
        if roots:
            base=folder(roots,sid)
            ref=base/'clean.flac'
            clean=pcm(ref,by_id[sid]['pcm_sha256'])
            if float(np.std(clean[:,0].astype('float64')-clean[:,1]))/32768<=.08:
                quiet_stereo.append(sid)
        for spec,r in zip(cases(i),group,strict=True):
            key=r['sample_id']
            check(all(r[k]==v for k,v in spec.items()),key)
            effects=r['effects']
            check(len({GROUP[x] for x in effects})==len(effects),key)
            check(sorted(v[0] for v in r['parameters'].values() if v)==sorted(effects),key)
            check(r['prompt'].strip() and r['alt_prompt'].strip(),key)
            check(r['clean_sha256']==by_id[sid]['pcm_sha256']!=r['input_sha256'],key)
            counts[r['group']]+=1
            coverage[r['group']].update(effects)
            if roots:
                path=base/(key+'.flac')
                x=pcm(path,r['input_sha256'])
                if 'stereo' in effects:check(np.array_equal(x[:,0],x[:,1]),key)
                paths.append([key,sid,r['group'],str(ref.resolve()),str(path.resolve())])
    check(counts=={'single':950,'double':500,'triple':250},'split counts')
    check(coverage['single']==dict.fromkeys(GROUP,50),'single coverage')
    summary=dict(dataset='MUSDB18-HQ-1700-v1',tracks=50,inputs=1700,counts=counts,
                 unique_inputs=len({r['input_sha256'] for r in rows}),coverage=coverage,
                 over_range_cases=sum(r['peak_overflows']>0 for r in rows),
                 upstream=REV,upstream_files=FILES)
    if roots:
        summary['low_side_sources']=quiet_stereo
        print('Verified 50 references and 1700 inputs')
    if index:
        check(bool(paths),'--index requires audio roots')
        with index.open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.writer(f)
            w.writerow(['sample_id','source_id','group','clean','input'])
            w.writerows(paths)
    return summary

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('audio',type=Path,nargs='*')
    parser.add_argument('--index',type=Path)
    opts=parser.parse_args()
    audit=json.loads((HERE/'audit.json').read_text('utf8'))
    for n,h in audit['files'].items():
        check(sha((HERE/n).read_bytes())==h,n)
    rows=[json.loads(r) for r in (HERE/'manifest.jsonl').read_text('utf8').splitlines()]
    info=validate(rows,json.loads((HERE/'sources.json').read_text('utf8')),opts.audio,opts.index)
    check(all(audit[k]==v for k,v in info.items()),'summary mismatch')
    print('PASS',info['dataset'],dict(info['counts']))
