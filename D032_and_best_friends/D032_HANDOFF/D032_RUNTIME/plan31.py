"""Locked D031 expansion. No test track access. Training selection independent of metrics."""
import hashlib,json
import numpy as np
from pathlib import Path
PAPER19=['clarity','boominess','airiness','brightness','darkness','muddiness','warmth','vocals','microphone','xband','small_room','big_room','mixed_room','real_rir','compression','punch','clipping','volume','destereo']
BLOCK={'airiness','darkness','small_room','big_room','mixed_room','real_rir','destereo','clipping'}
SR=44100; SEED=312026; BANK_SECONDS=8; STEPS=6000
def seed(*s):return int.from_bytes(hashlib.sha256('|'.join(map(str,s)).encode()).digest()[:4],'little')
def build(root):
    base=json.loads((Path(root)/'full_plan.json').read_text())
    old=[dict(r,origin='historical') for r in base if r['partition']=='fit']
    tracks=sorted({r['track'] for r in old}); cal=sorted({r['track'] for r in base if r['partition']=='calibration'})
    assert len(old)==450 and len(tracks)==30 and len(cal)==10 and not set(cal)&set(tracks)
    def mk(tr,kind,num,severity,split):
        s=seed('D031',split,tr,kind,num)
        # 30s context, multiple distinct intervals, may overlap within a track.
        window=int(np.random.default_rng(s).integers(0,61))
        cid='D031_'+hashlib.sha256(f'{split}:{tr}:{kind}:{num}'.encode()).hexdigest()[:26]
        return dict(cache_id=cid,case=cid,track=tr,kind=kind,severity=int(severity),partition=split,source='D031_AUG',origin='new',window=window,seed=s)
    aug=[]
    for i,tr in enumerate(tracks):
        aug += [mk(tr,k,0,1+(i+j)%3,'fit') for j,k in enumerate(PAPER19)]
        aug += [mk(tr,'mixed3',j,1+(i+j)%3,'fit') for j in range(6)]
        aug += [mk(tr,'clean',j,0,'fit') for j in range(2)]
    fit=sorted(old+aug,key=lambda r:r['cache_id']);assert len(fit)==1260 and len({r['cache_id'] for r in fit})==1260
    # 15/kind, plus 15 mixed and clean. Balance across source/severity by deterministic round-robin track.
    teachers=[]
    for k in PAPER19+['mixed3','clean']:
        rr=[r for r in fit if r['kind']==k]
        rr=sorted(rr,key=lambda r:seed('TEACHER',r['cache_id']))
        take=15 if k in PAPER19 else (10 if k=='mixed3' else 5)
        seen=set()
        for r in rr:
            if r['track'] not in seen:
                teachers.append(r['cache_id']);seen.add(r['track'])
                if len(seen)==take:break
        assert len(seen)==take,(k,len(seen))
    assert len(teachers)==300 and len(set(teachers))==300
    # Extra fit-disjoint stress calibration, no test. 100 cases.
    kinds=['airiness','darkness','small_room','big_room','mixed_room','real_rir','destereo','clipping','mixed3','clean']
    stress=[mk(t,k,0,0 if k=='clean' else 1+(i+j)%3,'stress_calibration') for i,t in enumerate(cal) for j,k in enumerate(kinds)]
    ev=sorted([dict(r,origin='historical') for r in base if r['partition']!='fit']+stress,key=lambda r:r['cache_id'])
    assert len(ev)==712 and not {r['track'] for r in ev}&set(tracks)
    return fit,ev,sorted(teachers)

def sampler(fit,steps=STEPS):
    # Fixed per-step global list, shared by all arms; exactly same crop centers.
    by={k:[i for i,r in enumerate(fit) if r['kind']==k] for k in PAPER19+['clean','mono','mixed3']}
    groups=[PAPER19,sorted(BLOCK),['mixed3'],['clean']]
    rng=np.random.default_rng(SEED)
    for _ in range(steps):
        items=[]
        for _ in range(4):
            group=groups[int(rng.choice(4,p=[.45,.25,.20,.10]))]
            k=group[int(rng.integers(len(group)))]; pool=by[k]
            # mono historical examples folded into stereo branch occasionally.
            if k=='destereo' and by['mono'] and rng.random()<.15:pool=by['mono']
            i=int(pool[int(rng.integers(len(pool)))]); center=int(rng.integers(3*SR,5*SR+1))
            items.append((i,center))
        yield items
