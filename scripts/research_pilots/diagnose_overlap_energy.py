import os
from pathlib import Path
import json,csv
import numpy as np
R=Path(r'D:\SonicMaster_Reproducing/artifacts/09_join_pilot');D=Path(os.environ.get('SONIC_JOIN_DATA',str(R/'download/join_smoke')));A=Path(os.environ.get('SONIC_JOIN_ANALYSIS',str(R/'analysis')));maps=json.loads((D/'chunk_map.json').read_text());rows=[]
for sid in sorted({m['source_id'] for m in maps}):
 for shift in [0,5]:
  ms=sorted([m for m in maps if m['source_id']==sid and m['shift']==shift],key=lambda m:m['index'])
  for prev,m in zip(ms[:-1],ms[1:]):
   offset=m['input_start']-prev['input_start'];length=prev['decoded_frames']-offset
   # Exclude any overlap containing padded input. Center 20% isolates the strongest mix.
   if prev['input_valid']<offset+length or m['input_valid']<length:continue
   left=np.load(D/f'{sid}_shift{shift}_chunk{prev["index"]}.npz');right=np.load(D/f'{sid}_shift{shift}_chunk{m["index"]}.npz')
   p=np.linspace(1,0,441000)[-length:];q=np.linspace(0,1,441000)[:length];a=p/(p+q);b=q/(p+q);sl=slice(int(.4*length),int(.6*length))
   for branch in ['vae','sonicmaster']:
    x=left[branch][offset:offset+length][sl];y=right[branch][:length][sl];w=a[sl,None];v=b[sl,None];mix=w*x+v*y
    e=float(np.mean(mix*mix));convex=float(np.mean(w*x*x+v*y*y))
    corr=float(np.sum(x*y)/(np.linalg.norm(x)*np.linalg.norm(y)+1e-20))
    rows.append(dict(source_id=sid,shift=shift,chunk=m['index'],branch=branch,overlap_start_seconds=m['input_start']/44100-shift,overlap_seconds=length/44100,cosine_similarity=corr,center_mix_energy_deficit_db=float(10*np.log10((e+1e-20)/(convex+1e-20))),interpretation='linear-mix energy versus weighted constituent energy; not audibility or clean error'))
with (A/'overlap_energy.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
summary=[]
for sid in sorted({r['source_id'] for r in rows}):
 for shift in [0,5]:
  for branch in ['vae','sonicmaster']:
   sub=[r for r in rows if r['source_id']==sid and r['shift']==shift and r['branch']==branch]
   summary.append(dict(source_id=sid,shift=shift,branch=branch,n=len(sub),mean_cosine_similarity=float(np.mean([r['cosine_similarity'] for r in sub])),mean_center_mix_energy_deficit_db=float(np.mean([r['center_mix_energy_deficit_db'] for r in sub]))))
(A/'overlap_energy_summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2))
