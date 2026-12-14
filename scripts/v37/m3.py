"""Matched coverage on full Val using only frozen OOF coefficients and X,S at decision time."""
from .worker import *
from .m2tail import tails
from .paired import draw_weights,interval,paired
from .summary import panel,guard_table
from scripts.v36.summarize_scores import REVERB
from sklearn.metrics import roc_auc_score,average_precision_score
from threadpoolctl import threadpool_limits
import torch

def select(source,rendered,mask):
    return {k:([b if use else a for a,b,use in zip(source[k],rendered[k],mask,strict=True)]
                 if k=='errors' else np.where(mask[:,None] if k=='emb' else mask,rendered[k],source[k])) for k in source}

def compare(rows, values, losses, clean, spec, group):
    # Keep every choice from the full policy, including when selecting rows for reporting.
    idx = [i for i, r in enumerate(rows) if group == 'all' or REVERB.intersection(r['degradations'])]
    sources = [rows[i]['source_id'] for i in idx]
    fields = {'pq': 'pq', 'ssim': 'ssim', 'kl1000': 'kl1000'}
    if group == 'reverb':
        fields[spec['reverb_extra']] = 'msd'
    metrics = {a: {k: v[key][idx] for k, key in fields.items()} for a, v in values.items()}
    for a in values:
        metrics[a]['mrstft'] = losses[a][idx]
    contrasts = [spec['primary'], *spec['secondary'], *spec['additional']]
    report = paired(sources, metrics, clean[idx], {a: v['emb'][idx] for a, v in values.items()}, contrasts)
    assert all(report[k] == expected for k, expected in spec['groups'][group].items())
    w, n, g = draw_weights(sources)
    totals = {a: w @ m['mrstft'] for a, m in metrics.items()}
    for a, b in contrasts:
        den = totals[b]
        assert den[0] > 0
        ratio = np.divide(totals[a], den, out=np.full(len(den), np.nan), where=den > 0)
        gain = interval(1 - ratio, n, g, False)
        gain['undefined_draws'] = int((den[1:10001] <= 0).sum())
        report['paired_contrasts'][a + '_minus_' + b]['relative_improvement'] = gain
    return report

def main(part):
    torch.set_num_threads(3)
    assert part in (0, 1)
    start=time.monotonic()
    inputs=read(Path('m3_measurements.json'))
    for name,h in inputs.items():
        assert sha(single(name))==h
    rows=c3.validation_rows()
    ids=[r['sample_id'] for r in rows]
    sources=[r['source_id'] for r in rows]
    frozen=read(single('policy.json'))
    assert ids==frozen['ids']
    assert 0 <= frozen['u_parity'] <= 1e-5 and 0 <= frozen['waveform_max_abs'] <= 2e-6
    assert frozen['fit_sha']==read(Path('fit_lock.json'))['sha256']
    assert frozen['protocol_sha']==sha(Path('protocol_M3.json'))
    keep={a:np.array(x,dtype=bool) for a,x in frozen['keep'].items()}
    assert all(v.shape==(560,) for v in keep.values())
    for name in ('R0','R1'):
        assert keep[name+'_80'].sum()==448
        assert keep[name+'_matched'].sum()==keep['M2'].sum()
    risk=frozen['risk']
    measured=read(single('m2_tail.json'))
    assert measured['torch_version']==str(torch.__version__)
    assert [r['sample_id'] for r in measured['cases']]==ids
    assert [r['source_id'] for r in measured['cases']]==sources
    assert keep['M2'].tolist()==[not r['switched'] for r in measured['cases']]
    prior=reference()
    old=panel(prior,ids,['input','A0',M0],True)
    if part==0:
        m0=old[M0]
        raw=read(single('m0_pcm16_loss.json'))
        assert raw['torch_version']==measured['torch_version'] and raw['encoding']=='PCM16'
        assert [r['sample_id'] for r in raw['cases']]==ids
        assert [r['source_id'] for r in raw['cases']]==sources
    else:
        raw=measured
        m0=panel(single('panel0/receipt.json').parent,ids,[M0,c3.LEARNED])[M0]
    es=np.array([r['A0'] for r in measured['cases']])
    ey=np.array([r['M0'] for r in raw['cases']])
    assert np.isfinite([es,ey]).all()
    val={a:select(old['A0'],m0,v) for a,v in keep.items()}
    val.update({M0:m0,'A0':old['A0']})
    losses={a:np.where(v,ey,es) for a,v in keep.items()}
    losses.update({M0:ey,'A0':es})
    spec = read(Path('protocol_M3_report.json'))
    assert spec['inputs']['protocol_M3.json'] == frozen['protocol_sha']
    assert spec['primary'] == ['R1_matched', 'M2']
    with np.load(prior/'embeddings.npz', allow_pickle=False) as z:
        clean = z['clean']
    report = compare(rows, val, losses, clean, spec, 'all')
    report['reverb'] = compare(rows, val, losses, clean, spec, 'reverb')
    report['report_protocol'] = sha(Path('protocol_M3_report.json'))
    w,n,g=draw_weights(sources)
    report['guards']=guard_table(rows,{**val,'input':old['input']},spec['diagnostics'])
    report['kept']={k:int(v.sum()) for k,v in keep.items()}
    report['classification']={a:dict(auroc=float(roc_auc_score(ey>es,v)),auprc=float(average_precision_score(ey>es,v))) for a,v in risk.items()}
    harm=ey-es
    benefit=np.maximum(-harm,0)
    damage=np.maximum(harm,0)
    report['diagnostics']={}
    for arm in spec['diagnostics']:
        mask=keep[arm]
        h=losses[arm]-es
        p95,cvar=tails(w,h)
        def fraction(numerator,denominator):
            den=w@denominator
            if den[0]==0:return dict(estimate=None,ci95=None,reason='zero denominator')
            values=np.divide(w@numerator,den,out=np.full(len(den),np.nan),where=den>0)
            return {**interval(values,n,g,False),'undefined_draws':int((den[1:10001]==0).sum())}
        report['diagnostics'][arm]=dict(gain_retained=fraction(benefit*mask,benefit),
            harm_removed=fraction(damage*(~mask),damage),p95=interval(p95,n,g,False),
            cvar90=interval(cvar,n,g,False),returned_to_A0=int((~mask).sum()))
    report['policy_sha256']=sha(single('policy.json'))
    report['inputs']=inputs
    report['seconds']=time.monotonic()-start
    report['cohort']='Val development 560'
    report['encoding']='PCM16' if part==0 else 'PCM24'
    save(OUT/'result.json',report)
if __name__=='__main__':
    with threadpool_limits(1):main(int(sys.argv[1]))
