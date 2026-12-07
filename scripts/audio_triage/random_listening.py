"""Export a fixed, stratified listening sample and aligned six-second WAVs."""
import json
import random
from collections import Counter
from pathlib import Path

import numpy as np
from instrumental_pilot import ART, ROOT, FRAMES, RATE, load, read, write

OUT = ROOT/'outputs/random_listening_190'
SEED = 20261113
BRANCHES = ('clean','input','sonicmaster')


def main():
    rng = random.Random(SEED)
    inventory = {r['sample_id']:r for r in load(ART/'15_audio_triage_20261111/inventory.json')}
    manifest = ART/'14_run7000/manifest7000.jsonl'
    rows = [r for r in map(json.loads,manifest.read_text(encoding='utf8').splitlines())
            if len(r['degradations_specifics'])==1 and not r.get('hidden_clipping',[False])[0]]
    strata = {}
    for r in rows:
        key = (r['degradations_specifics'][0],r['vocalinstrumental'])
        strata.setdefault(key,[]).append(r)
    assert set(strata)=={(metric,vocal) for metric,_ in strata for vocal in ('vocal','instrumental')
                         if metric!='vocal' or vocal=='vocal'}
    selected, used = [], set()
    for key in sorted(strata,key=lambda k:(len(strata[k]),k)):
        candidates = sorted(strata[key],key=lambda r:r['sample_id'])
        rng.shuffle(candidates)
        count = 0
        for r in candidates:
            if r['source_id'] in used:
                continue
            selected.append(r)
            used.add(r['source_id'])
            count += 1
            if count==(10 if key==('vocal','vocal') else 5):
                break
        assert count==(10 if key==('vocal','vocal') else 5),key
    rng.shuffle(selected)
    (OUT/'audio').mkdir(parents=True,exist_ok=True)
    cards = []
    for order,m in enumerate(selected,1):
        sid=m['sample_id']
        audio={k:read(inventory[sid]['assets'][k]) for k in BRANCHES}
        n=min(map(len,audio.values()))
        starts=list(range(0,n-FRAMES+1,FRAMES))
        if starts[-1]+FRAMES<n:
            starts.append(n-FRAMES)
        segments=[]
        for j,a in enumerate(starts,1):
            key=f'{sid}_{j:02d}'
            clips={k:y[a:a+FRAMES] for k,y in audio.items()}
            gains={k:32768*10**(-23/20)/max(1,np.sqrt(np.mean(y.astype('float64')**2))) for k,y in clips.items()}
            peak=max(np.max(np.abs(y.astype('float64')))*gains[k] for k,y in clips.items())
            scale=min(1,32767*10**(-3/20)/max(1,peak))
            for k,y in clips.items():
                write(OUT/'audio'/f'{key}_{k}_raw.wav',y)
                write(OUT/'audio'/f'{key}_{k}_matched.wav',np.rint(y*gains[k]*scale))
            segments.append(dict(key=key,start_frame=a,start=a/RATE,end=(a+FRAMES)/RATE))
        cards.append(dict(order=order,id=sid,source=str(m['source_id']),
                          vocal=m['vocalinstrumental'],metric=m['degradations_specifics'][0],
                          tracking=m['degradation_tracking'],segments=segments))
        if order%25==0:
            print(f'{order}/190',flush=True)
    data=dict(seed=SEED,cards=cards)
    (OUT/'review_data.json').write_text(json.dumps(data,ensure_ascii=False),encoding='utf8')
    template=Path(__file__).with_name('random_listening.html').read_text(encoding='utf8')
    (OUT/'index.html').write_text(template.replace('__DATA__',json.dumps(data,ensure_ascii=False).replace('</','<\\/')),encoding='utf8')
    print(len(cards),sum(len(c['segments']) for c in cards),Counter(c['vocal'] for c in cards),flush=True)


if __name__=='__main__':
    main()
