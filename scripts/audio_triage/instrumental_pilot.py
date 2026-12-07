"""Build a stratified 15-clip pilot from locally verified pipeline WAVs."""
import csv
import hashlib
import io
import json
import random
import wave
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT/'artifacts'
OUT = ROOT/'outputs/instrumental_pilot_6s'
RATE = 44100
FRAMES = 6*RATE
GROUPS = ('EQ','Dynamics','Reverb','Amplitude','Stereo')
BRANCHES = ('clean','input','vae','sonicmaster')


def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def read(asset):
    raw = (ROOT/asset['path']).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==asset['sha256']
    with wave.open(io.BytesIO(raw)) as f:
        assert (f.getnchannels(),f.getsampwidth(),f.getframerate())==(2,2,RATE)
        return np.frombuffer(f.readframes(f.getnframes()),dtype='<i2').reshape(-1,2)


def write(path, samples):
    with wave.open(str(path),'wb') as f:
        f.setparams((2,2,RATE,0,'NONE','not compressed'))
        f.writeframes(samples.astype('<i2',copy=False).tobytes())


def pick_onset(clean, last_start):
    hop = RATE//50
    blocks = clean[:len(clean)//hop*hop].reshape(-1,hop,2).astype('float64')
    energy = np.sqrt(np.mean(blocks**2,axis=(1,2)))
    score = np.zeros_like(energy)
    for i in range(10,len(energy)-5):
        before = np.median(energy[i-10:i-2])
        after = np.max(energy[i:i+3])
        score[i] = (after-before)*np.log1p(after/(before+64))
    onset = int(np.argmax(score))*hop
    start = max(0,min(last_start,onset-2*RATE))
    return start,(onset-start)/RATE


def main():
    rng = random.Random(20261113)
    inventory = {r['sample_id']:r for r in load(ART/'15_audio_triage_20261111/inventory.json')}
    manifest = ART/'14_run7000/manifest7000.jsonl'
    meta = {r['sample_id']:r for r in map(json.loads,manifest.read_text(encoding='utf-8').splitlines())
            if r['vocalinstrumental']=='instrumental' and not r.get('hidden_clipping',[False])[0]}
    with (ART/'07_run1400/evaluation/audio_inventory.csv').open(encoding='utf-8-sig') as f:
        hashes = {r['sample_id']:r['sha256'] for r in csv.DictReader(f) if r['branch']=='vae'}
    for p in (ART/'14_run7000/evaluation/kl_ssim').glob('*/samples/*.json'):
        r=load(p)
        hashes[r['sample_id']]=r['hashes']['vae']
    pool=defaultdict(list)
    for p in sorted(ART.rglob('*_vae.wav')):
        sid=p.stem.removesuffix('_vae')
        if sid in meta and sid in inventory and sid in hashes:
            for group in meta[sid]['degradations']:
                pool[group].append((sid,p))
    used=set()
    previous=ROOT/'outputs/instrumental_pilot_10s/review_data.json'
    previous_sources={c['source_id'] for c in load(previous)['cards']} if previous.exists() else set()
    cards=[]
    (OUT/'audio').mkdir(parents=True,exist_ok=True)
    for group in sorted(GROUPS,key=lambda g:len(pool[g])):
        rng.shuffle(pool[group])
        pool[group].sort(key=lambda entry:(meta[entry[0]]['source_id'] in previous_sources,
                                         len(meta[entry[0]]['degradations_specifics'])))
        count=0
        for sid,path in pool[group]:
            m=meta[sid]
            if m['source_id'] in used or hashlib.sha256(path.read_bytes()).hexdigest()!=hashes[sid]:
                continue
            row=inventory[sid]
            assets={**row['assets'],'vae':{'path':path.relative_to(ROOT).as_posix(),'sha256':hashes[sid]}}
            audio={b:read(assets[b]) for b in BRANCHES}
            last=min(map(len,audio.values()))-FRAMES
            if last<0:
                continue
            start,cue=pick_onset(audio['clean'][:last+FRAMES],last)
            clip={b:y[start:start+FRAMES] for b,y in audio.items()}
            rms={b:np.sqrt(np.mean(y.astype('float64')**2)) for b,y in clip.items()}
            if min(rms.values())==0:
                continue
            gains={b:32768*10**(-23/20)/v for b,v in rms.items()}
            peak=max(np.max(np.abs(y.astype('float64')))*gains[b] for b,y in clip.items())
            headroom=min(1,32767*10**(-3/20)/peak)
            for b,y in clip.items():
                write(OUT/'audio'/f'{sid}_{b}_raw.wav',y)
                write(OUT/'audio'/f'{sid}_{b}_matched.wav',np.rint(y*gains[b]*headroom))
            a,z=start/RATE,(start+FRAMES)/RATE
            track=m['degradation_tracking']
            metric=track[group][0]
            detail='Input: '+', '.join(f'{k} ({v[0]})' for k,v in track.items() if v)
            if track.get('Amplitude') and track['Amplitude'][0]=='volume':
                detail+=f' ×{track["Amplitude"][1][0]:g} sau chuẩn hóa peak'
            cards.append(dict(sample_id=sid,source_id=m['source_id'],cohort=group,
                start=a,end=z,genre=row['genre'],pq=row['pq'],metric=metric,
                event=dict(kind='pilot',start=a+cue,end=a+cue+.06),cue_seconds=cue,
                degradation_text=detail,degradation_tracking=track,prompt=m['prompt'],
                selection_note=f'Nghe tiếng bật lên quanh {cue:.2f} giây trong đoạn Clean, rồi so với SonicMaster ở cùng mốc.',
                gain_db={b:float(20*np.log10(gains[b]*headroom)) for b in BRANCHES},
                assets=assets,start_frame=start))
            used.add(m['source_id'])
            count+=1
            if count==3:
                break
        if count!=3:
            raise RuntimeError(f'{group}: only {count} verified cases')
    cards.sort(key=lambda c:(GROUPS.index(c['cohort']),c['sample_id']))
    payload=dict(deck='instrumental',review_id='instrumental-pilot-6s',clip_seconds=6,scanned=len(cards),
        expected=15,cards=cards,filters=[[g,g+' (3)'] for g in GROUPS],
        description='15 đoạn instrumental, mỗi đoạn 6 giây. Ba mẫu cho mỗi nhóm suy hao input. '
                    'Dùng mốc gợi ý để tìm một tiếng cụ thể trước khi nghe đối chiếu.')
    (OUT/'review_data.json').write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding='utf-8')
    template=Path(__file__).with_name('review_template.html').read_text(encoding='utf-8')
    (OUT/'index.html').write_text(template.replace('__DATA__',json.dumps(payload,ensure_ascii=False).replace('</','<\\/')),encoding='utf-8')
    print(f'Exported {len(cards)} clips across {len(used)} sources')


if __name__=='__main__':
    main()
