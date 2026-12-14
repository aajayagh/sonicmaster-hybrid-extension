"""Build an anonymized, loudness-matched research packet in a private Kaggle session."""
from pathlib import Path
import argparse,csv,json,secrets,random,shutil,hashlib,subprocess,sys
import numpy as np
import soundfile as sf
from collections import Counter
ARMS=['input','A0','base_ctf','candidate','clean']
STRATA=('reverb','eq','dynamics','multi')
SEED=42
def stratum(row):
    tags=set(row['tags'])
    if len(tags)>1:return 'multi'
    if tags & {'small','big','real','mix'}:return 'reverb'
    if tags & {'clip','comp','punch','stereo','volume'}:return 'dynamics'
    return 'eq'

def sample(rows):
    rng=random.Random(SEED)
    used=set()
    chosen=[]
    for group in STRATA:
        options=sorted([x for x in rows if stratum(x)==group],key=lambda t:t['id'])
        rng.shuffle(options)
        for mode,amount in [('win',3),('loss',3),('random',4)]:
            left=[r for r in options if r['source_id'] not in used]
            if mode!='random':left=[r for r in left if (1 if mode=='win' else -1)*r['ssim_delta']>0]
            take=0
            for r in left:
                if r['source_id'] in used:continue
                used.add(r['source_id'])
                chosen.append((group,mode,r));take+=1
                if take==amount:break
            if mode=='random':
                for r in options:
                    if sum(g==group for g,_,_ in chosen)>=10:break
                    if r['source_id'] not in used:
                        used.add(r['source_id']);chosen.append((group,'random',r))
    assert all(5<=n<=10 for n in Counter(t[0] for t in chosen).values())
    assert len(chosen)>=35 and len({t[0] for t in chosen})==4
    return chosen

def build(path,tag):
    import pyloudnorm as pyln
    if not tag.isascii() or not tag.isalnum():raise ValueError('Invalid anonymous code')
    if not Path('/kaggle/working').is_dir():raise ValueError('Kaggle only')
    data=json.loads(path.read_bytes())
    assert data['cohort'] in ('independent','development') and data['frozen_candidate']
    root=Path('/kaggle/working/listening')/tag
    root.mkdir(parents=True,exist_ok=False)
    meter=pyln.Meter(44100)
    rng=secrets.SystemRandom()
    cards=[];key=[]
    for group,mode,row in sample(data['rows']):
        waves={}
        levels={}
        card=secrets.token_hex(10)
        for arm in ARMS:
            p=Path(row['paths'][arm])
            if hashlib.sha256(p.read_bytes()).hexdigest()!=row['sha256'][arm]:raise ValueError('Source hash')
            x,sr=sf.read(p,frames=1320960,always_2d=True)
            assert x.shape==(1320960,2) and sr==44100 and np.isfinite(x).all()
            levels[arm]=meter.integrated_loudness(x)
            if not np.isfinite(levels[arm]):raise ValueError('Silent audio')
            waves[arm]=x
        target=min([-16.]+[levels[a]-1.-20*np.log10(abs(x).max()) for a,x in waves.items()])
        order=rng.sample(ARMS,len(ARMS))
        for token,arm in zip('RABCDE',['clean',*order]):
            gain=target-levels[arm]
            x=waves[arm]*10**(gain/20)
            file=root/f'{card}-{token}.wav'
            sf.write(file,x,44100,subtype='PCM_24')
            y,_=sf.read(file)
            measured=meter.integrated_loudness(y)
            assert abs(measured-target)<.1 and abs(y).max()<1
            key.append(dict(card=card,token=token,arm=arm,group=group,mode=mode,id=row['id'],
                   source=row['source_id'],gain_db=gain,target_lufs=target,actual_lufs=measured))
        cards.append(card)
    rng.shuffle(cards)
    (root/'index.html').write_text(Path('listener.html').read_text().replace('__CARDS__',json.dumps(cards)).replace('__LISTENER__',json.dumps(tag)))
    private=root.parent/(tag+'-key.json')
    private.write_text(json.dumps(key,indent=2))
    assert len(key)==6*len(cards) and len(set(cards))==len(cards)
    assert len(list(root.glob('*.wav')))==len(key)
    assert len({r['source'] for r in key})==len(cards)
    assert private.parent!=root
    print('Pack',len(cards),'items, separate key',flush=True)
    return dict(cards=len(cards),files=len(key),unique_sources=len(cards),key_separate=True,
        max_abs_loudness_gap=float(max(abs(r['target_lufs']-r['actual_lufs']) for r in key)),
        strata=dict(Counter(r['group'] for r in key if r['token']=='R')),
        sampling=dict(Counter(r['mode'] for r in key if r['token']=='R')))

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('manifest',type=Path)
    ap.add_argument('listener',help='Anonymous assignment code')
    a=ap.parse_args()
    assert a.listener.isalnum()
    build(a.manifest,a.listener)
