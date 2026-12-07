"""Listen to the 30 lowest Bright errors in the benchmark."""
import csv
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
from instrumental_pilot import ART, ROOT, RATE, FRAMES, load, read, write

OUT = ROOT/'outputs/bright_lowest30'
BRANCHES = ('clean','input','sonicmaster')


def main():
    manifest = ART/'14_run7000/manifest7000.jsonl'
    metadata = {m['sample_id']:m for m in map(json.loads,manifest.read_text(encoding='utf8').splitlines())
                if 'bright' in m['degradations_specifics']}
    inventory = {r['sample_id']:r for r in load(ART/'15_audio_triage_20261111/inventory.json')}
    scores = defaultdict(dict)
    path = ART/'14_run7000/evaluation/attributes/per_sample_attributes_7000.csv'
    with path.open(encoding='utf-8-sig') as f:
        for row in csv.DictReader(f):
            if row['metric']=='bright' and row['sample_id'] in metadata:
                scores[row['sample_id']][row['branch']]=float(row['value'])
    assert set(scores)==set(metadata)
    ranked = sorted(scores,key=lambda sid:(scores[sid]['sonicmaster'],sid))[:30]
    (OUT/'audio').mkdir(parents=True,exist_ok=True)
    cards = []
    for rank,sid in enumerate(ranked,1):
        m,row = metadata[sid],inventory[sid]
        wav = {k:read(row['assets'][k]) for k in BRANCHES}
        duration = min(map(len,wav.values()))
        # Select the most energetic clean window, independently of output or Bright score.
        clean = wav['clean'][:duration].astype('float64')
        sums = np.r_[0,np.cumsum(np.sum(clean**2,axis=1))]
        starts = np.arange(0,duration-FRAMES+1,RATE//10)
        a = int(starts[np.argmax(sums[starts+FRAMES]-sums[starts])])
        b = a+FRAMES
        clips = {k:y[a:b] for k,y in wav.items()}
        gains = {k:32768*10**(-23/20)/max(1,np.sqrt(np.mean(y.astype('float64')**2))) for k,y in clips.items()}
        peak = max(np.max(np.abs(y.astype('float64')))*gains[k] for k,y in clips.items())
        headroom = min(1,32767*10**(-3/20)/max(1,peak))
        for k,y in clips.items():
            write(OUT/'audio'/f'{sid}_{k}_raw.wav',y)
            write(OUT/'audio'/f'{sid}_{k}_matched.wav',np.rint(y*gains[k]*headroom))
        effects = list(m['degradations_specifics'])
        if m.get('hidden_clipping',[False])[0]:
            effects.append('clipping bổ sung')
        score_text = ' · '.join(f'{label} {scores[sid][k]:.8f}' for k,label in
                              [('input','Input'),('vae','VAE-only'),('sonicmaster','SonicMaster')])
        cards.append(dict(sample_id=sid,source_id=m['source_id'],genre=row['genre'],pq=row['pq'],
            cohort='bright',rank=rank,bright=scores[sid],start=a/RATE,end=b/RATE,start_frame=a,
            event=dict(kind='bright',start=a/RATE,end=b/RATE),
            degradation_text=f'#{rank} · Input: '+', '.join(effects)+f' · Bright cả clip: {score_text}',
            degradation_tracking=m['degradation_tracking'],prompt=m['prompt'],
            gain_db={k:float(20*np.log10(v*headroom)) for k,v in gains.items()}))
    payload=dict(deck='bright',review_id='bright-lowest30',scanned=len(scores),expected=len(scores),cards=cards,
        description=f'30/{len(scores)} mẫu có suy hao Bright, xếp tăng dần theo sai số Bright của SonicMaster so với Clean. '
                    'Điểm đo trên clip benchmark. Mỗi thẻ phát cùng một đoạn 6 giây của ba bản.')
    (OUT/'review_data.json').write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding='utf8')
    template=Path(__file__).with_name('review_template.html').read_text(encoding='utf8')
    (OUT/'index.html').write_text(template.replace('__DATA__',json.dumps(payload,ensure_ascii=False).replace('</','<\\/')),encoding='utf8')
    print(len(scores),len(cards),cards[0]['sample_id'],cards[0]['bright'],cards[-1]['bright'])


if __name__=='__main__':
    main()
