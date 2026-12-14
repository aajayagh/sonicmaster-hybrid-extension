"""Paired arm inference. Evaluation labels appear only after rendering is closed."""
from scripts.v37.worker import *
from scripts.v37.export import gates
from scripts.v37.paired import paired,guard,draw_weights
from scripts.v36.summarize_scores import GUARDS,REVERB
from scipy import stats
from threadpoolctl import threadpool_limits

def panel(folder,ids,arms,prior=False):
    if not prior:
        receipt=read(folder/'receipt.json')
        for k,v in receipt['scores'].items():assert sha(folder/k)==v
        assert set(arms)==set(receipt['arms'])
    spectral=read(folder/'spectral.json')
    pq=read(folder/'pq.json')
    assert pq['ids']==ids==sorted(spectral)
    values={}
    with np.load(folder/'embeddings.npz',allow_pickle=False) as z:
        assert list(z['ids'])==ids
        for a in arms:
            val={k:np.array([spectral[sid][a].get(k,np.nan) for sid in ids]) for k in ['ssim','kl1000','msd']}
            val['pq']=np.asarray(pq['scores'][a])
            val['errors']=[spectral[sid][a]['guard_errors'] for sid in ids]
            val['emb']=z[a]
            assert all(np.isfinite(val[k]).all() for k in ['ssim','kl1000','pq','emb'])
            values[a]=val
    return values

def groups(rows,values,clean,contrasts):
    tags=[set(r['degradations']) for r in rows]
    filters={'all':lambda t:True,'reverb':lambda t:bool(REVERB&t),'non_reverb':lambda t:not REVERB&t,
        'single':lambda t:len(t)==1,'double':lambda t:len(t)==2,'triple':lambda t:len(t)==3}
    result={}
    for group,keep in filters.items():
        idx=np.array([i for i,t in enumerate(tags) if keep(t)])
        if not len(idx):continue
        fields={'pq':'pq','ssim':'ssim','kl1000':'kl1000'}
        if group=='reverb':fields['reverb_msd']='msd'
        print(group,len(idx),flush=True)
        result[group]=paired([rows[i]['source_id'] for i in idx],
            {a:{k:v[m][idx] for k,m in fields.items()} for a,v in values.items()},
            clean[idx],{a:v['emb'][idx] for a,v in values.items()},contrasts)
    return result

def guard_table(rows,base,arms,teacher='A0'):
    result={}
    for a in arms:
        att={}
        for tag in GUARDS:
            idx=[i for i,r in enumerate(rows) if tag in r['degradations']]
            att[tag]=guard([rows[i]['source_id'] for i in idx],*[[base[arm]['errors'][i][tag] for i in idx] for arm in ['input',teacher,a]])
        result[a]=dict(attributes=att,violations=[t for t,m in att.items() if m.get('violated')])
    return result

def hard(a,scores,guards,t='A0'):
    return not guards[a]['violations'] and scores[a]['kl1000']<=1.05*scores[t]['kl1000'] and scores[a]['ssim']>=scores[t]['ssim']+.12

def frontier(points):
    result=[]
    top=-np.inf
    for x,y in sorted(points,reverse=True):
        if y>top:result.append((x,y));top=y
    return result[::-1]

def matched(rows,values):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    w,n,g=draw_weights([r['source_id'] for r in rows])
    control=[M0,'r0.25','r0.5','r0.75','r1']
    env=[M0,'k05','k1']
    d={a:np.column_stack([w@values[a][k]/w.sum(1) for k in ('pq','ssim')]) for a in set(control+env)}
    out={}
    for a in env:
        delta=[]
        for i,(x,y) in enumerate(d[a][:10001]):
            xx,yy=zip(*frontier([tuple(d[m][i]) for m in control]))
            delta.append(float(y-np.interp(x,xx,yy)) if xx[0]<=x<=xx[-1] else None)
        valid=[v for v in delta[1:] if v is not None]
        ci=np.quantile(valid,[.025,.975]).tolist() if valid else None
        out[a]=dict(delta_ssim=delta[0],ci95=ci,valid=len(valid),undefined=10000-len(valid),
            better=bool(delta[0] is not None and len(valid)>=9500 and ci[0]>0))
    fig,ax=plt.subplots(figsize=(8,5),layout='constrained')
    xx,yy=zip(*frontier([tuple(d[m][0]) for m in control]))
    ax.plot(xx,yy,color='#106b77',lw=1.6,label='M1 · Pareto')
    for a in control+env[1:]:
        x,y=d[a][0]
        color='#106b77' if a in control else '#bc4a25'
        ax.scatter(x,y,c=color,s=38)
        ax.annotate({M0:'M0 · r=0','k05':'EnvA0 κ=0.5','k1':'EnvA0 κ=1'}.get(a,a),(x,y),xytext=(5,6 if a!='k1' else -14),textcoords='offset points',color=color)
    ax.margins(.18,.15);ax.set(xlabel='Audiobox PQ',ylabel='Mel-SSIM',title='Val 560 · M1 và EnvA0 · PCM24')
    ax.grid(alpha=.2);ax.legend();fig.savefig(OUT/'pareto.png',dpi=170);plt.close(fig)
    return out

def main(stage):
    parity=gates()
    rows=c3.validation_rows()
    ids=[r['sample_id'] for r in rows]
    ref=reference()
    original=panel(ref,ids,c3.ARMS,True)
    with np.load(ref/'embeddings.npz',allow_pickle=False) as z:clean=z['clean']
    vals={a:original[a] for a in ['input','A0']}
    for i,arms in enumerate([(M0,c3.LEARNED),(BASE,c3.FIXED)]):
        vals.update(panel(single(f'panel{i}/receipt.json').parent,ids,arms))
    report=dict(stage=stage,protocol=sha(Path('A1.json')),build=read(Path('build.json')),parity=parity,clips=560,sources=80)
    if stage==0:
        refarms=['A0',BASE,*c3.CANDIDATES]
        systems={k:vals[k] for k in refarms}
        systems.update({a+'_16':original[a] for a in refarms[1:]})
        contrasts=[(a,'A0') for a in systems if a!='A0']+[(a,a+'_16') for a in refarms[1:]]
        contrasts+=[(c3.FIXED,M0),(M0,c3.LEARNED)]
        report['groups']=groups(rows,systems,clean,contrasts)
        scores=report['groups']['all']['systems']
        report['guards']=guard_table(rows,{**vals,**systems},refarms[1:]+[a+'_16' for a in refarms[1:]])
        selected,gate=c3.select_candidate(scores,{k:v['violations'] for k,v in report['guards'].items()})
        report['decision']=dict(selected=selected,gates=gate,group_pq={a:scores[a]['pq']>=scores['A0']['pq']-.05 for a in refarms[1:]})
        filename='c3b_A1_selection.json'
    elif stage==1:
        for folder,arms in [('panel2',['k05','k1']),('panel3',['M2'])]:
            vals.update(panel(single(folder+'/receipt.json').parent,ids,arms))
        if Path('m1_return.json').is_file():
            from .score_mount import restore
            mix_receipts=restore(single('m1_score_files.json'),read(Path('m1_return.json')),TMP/'score-return')
        else:
            mix_receipts=[single(f'mixscore{i}/receipt.json') for i in range(4)]
        mix_meta=[read(p) for p in mix_receipts]
        assert len({d['manifest'] for d in mix_meta})==1
        assert all(d['protocol']==sha(Path('env.json')) and d['a1']==sha(Path('A1.json')) for d in mix_meta)
        assert all(d['versions']==read(single('panel0/receipt.json'))['versions'] for d in mix_meta)
        for p,r in zip(mix_receipts,ENV['M1']['r'][1:],strict=True):
            vals.update(panel(p.parent,ids,[f'r{r:g}']))
        report['mix_manifest']=mix_meta[0]['manifest']
        report['mix_receipts']=[sha(p) for p in mix_receipts]
        report['env_protocol']=sha(Path('env.json'))
        targets=[M0,'k05','k1','M2','r0.25','r0.5','r0.75','r1']
        report['groups']=groups(rows,{a:vals[a] for a in ['A0',*targets]},clean,[(a,b) for a in targets for b in ('A0',M0) if a!=b])
        scores=report['groups']['all']['systems']
        report['guards']=guard_table(rows,vals,targets)
        report['matched']=matched(rows,vals)
        options=[(0,M0),(.5,'k05'),(1,'k1')]
        passes=[(k,a) for k,a in options if hard(a,scores,report['guards']) and scores[a]['pq']>=scores[M0]['pq']-.01]
        k,a=passes[0] if passes else options[0]
        report['decision']=dict(kappa=k,arm=a,passes=bool(passes),pq_margin_met=scores[a]['pq']>=scores['A0']['pq']-.05,
            matched_better=report['matched'][a]['better'])
        filename='env_result.json'
    elif stage==2:
        baseline=single('blindref/receipt.json')
        measured=single('blindscore/receipt.json')
        m=read(measured)
        k=read(single('env_result.json'))['decision']['kappa']
        assert m['baseline']==sha(baseline) and m['kappa']==k
        assert m['versions']==read(baseline)['versions']
        assert m['protocol']==read(baseline)['protocol']==sha(Path('env.json'))
        arms=['A0_blind','M0_blind']+(['EnvA0_blind'] if k>0 else [])
        vals.update(panel(baseline.parent,ids,arms[:1]))
        vals.update(panel(measured.parent,ids,arms[1:]))
        report['blind_receipts']=[sha(baseline),sha(measured)]
        report['env_protocol']=m['protocol']
        comparisons=[('M0_blind','A0_blind'),('M0_blind',M0)]
        if 'EnvA0_blind' in arms:comparisons.append(('EnvA0_blind','A0_blind'))
        report['groups']=groups(rows,{k:vals[k] for k in [M0,'A0',*arms]},clean,comparisons)
        report['guards']=guard_table(rows,vals,arms,'A0_blind')
        report['guards'].update(guard_table(rows,vals,[M0]))
        report['warnings']={}
        for a,b in comparisons:
            m=report['groups']['all']['paired_contrasts'][a+'_minus_'+b]
            report['warnings'][a+'_minus_'+b]=dict(pq=m['pq']['estimate']<=-.05 and m['pq']['ci95'][1]<0,
                ssim=m['ssim']['estimate']<=-.02,guards=len(report['guards'][a]['violations'])>len(report['guards'][b]['violations']))
        filename='blind_result.json'
    else:raise ValueError(stage)
    save(OUT/filename,report)
if __name__=='__main__':
    with threadpool_limits(1):main(int(sys.argv[1]))
