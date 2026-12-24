"""Exploratory comparison of the frozen SC203 T4 scores. Run from repo root with Python 3.11 and Git commit f0f2335."""
import io,csv,subprocess,statistics
s=subprocess.check_output(['git','show','f0f2335:docs/integration/final_test/Results-11900.csv']).decode('utf8')
rows=list(csv.DictReader(io.StringIO(s)))
systems=['input','A0','v3','v4','v5_b','v4_d032_b_noeq_reflect','v4_d032_c_noeq_reflect']
d={k:{r['sample_id']:r for r in rows if r['method']==k} for k in systems}
assert len(rows)==11900 and len(d['A0'])==1700 and all(m.keys()==d['A0'].keys() for m in d.values())
for key,r in d['A0'].items():
    assert all((r['source_id'],r['effects'],r['group'])==(m[key]['source_id'],m[key]['effects'],m[key]['group']) for m in d.values())
from random import Random
from pathlib import Path
from collections import defaultdict
pairs=[('v5_b','A0','pq'),('v5_b','v4','pq'),('v4_d032_b_noeq_reflect','v4','pq'),('v4_d032_c_noeq_reflect','v4','pq'),('v4_d032_b_noeq_reflect','v4','kl1000'),('v4_d032_c_noeq_reflect','v4','kl1000')]
tags={'big','real','mix','small'}
by=defaultdict(list)
for k,r in d['A0'].items():
    v=bool(set(r['effects'].split())&tags)
    for g in ['all',r['group']]:by[(g,v)].append(k)
assert [len(by[(g,v)]) for g in ['all','single','double','triple'] for v in [False,True]]==[1055,645,750,200,277,223,28,222]
songs=sorted({r['source_id'] for r in d['A0'].values()})
assert len(songs)==50
rng=Random(203)
draws=[rng.choices(range(50),k=50) for _ in range(10000)]
def interval(seq):
    q=statistics.quantiles(seq,n=1000,method='inclusive')
    return round(q[24],6),round(q[974],6)
with Path(__file__).with_suffix('.csv').open('w',encoding='utf8',newline='') as f:
    w=csv.writer(f)
    w.writerow(['group','subset','n','songs','model','baseline','metric','delta','lo95','hi95'])
    for a,b,m in pairs:
        def diff(k):return float(d[a][k][m])-float(d[b][k][m])
        both=[]
        for g in ['all','single','double','triple']:
            for v in [False,True]:
                ids=by[g,v]
                per=defaultdict(list)
                for k in ids:per[d['A0'][k]['source_id']].append(diff(k))
                est=statistics.mean(map(diff,ids))
                ci=('','')
                if g=='all':
                    assert len(per)==50
                    sums=[sum(per[j]) for j in songs]
                    counts=[len(per[j]) for j in songs]
                    boot=[sum(sums[i] for i in sample)/sum(counts[i] for i in sample) for sample in draws]
                    both.append((est,boot))
                    ci=interval(boot)
                w.writerow([g,'reverb' if v else 'non_reverb',len(ids),len(per),a,b,m,round(est,6),*ci])
        w.writerow(['all','reverb_minus_non_reverb',1700,50,a,b,m,round(both[1][0]-both[0][0],6),*interval([rv-nr for rv,nr in zip(both[1][1],both[0][1])])])
